#!/usr/bin/env python3
"""Generate the exact Q16 QR50 variance-operation candidate from banked NOBP RTL.

Uses floor(S^2/n) = q*(S+r) + floor(r^2/n), where S=q*n+r.
The Q16 objective is unchanged. The shared word narrows 52->50 bits,
multiplier input 26->20 bits, and restoring divider runs 26 or 12 cycles.
"""
from __future__ import annotations
import argparse
import re
import runpy
from pathlib import Path


def replace_exact(text: str, old: str, new: str, count: int, label: str) -> str:
    found = text.count(old)
    if found != count:
        raise ValueError(f"{label}: expected {count} occurrences, found {found}")
    return text.replace(old, new)


def transform_assembler(source: str) -> str:
    source = replace_exact(
        source,
        '"nop lda ldb lxa lxb sta sxa ai bi index alu branch jump mul div log exp io".split()',
        '"nop lda ldb lxa lxb sta sxa ai bi index alu branch jump mul div log exp io variance".split()',
        1, "opcode list")
    source = replace_exact(
        source,
        "sum_sq, interval_sq, d_square, best, trial, curve_span, score_left, score, best_score = (cell(4) for _ in range(9))",
        "sum_sq, interval_sq, d_square, best, trial, curve_span = (cell(3) for _ in range(6))\nscore_left, score, best_score = (cell(4) for _ in range(3))",
        1, "DP-cost scratch widths")
    old = 'calc("mul", span_log, span_log)\naccess(count, "b")\nop("div")'
    return replace_exact(source, old, 'calc("variance", span_log, count)', 3,
                         "interval variance sequences")


def patch_rom(rtl: str, program: list[int]) -> str:
    low_pat = re.compile(r'(when\s+)(\d+)(\s*=>\s*instruction_low <= ")[01]{18}(";)')
    high_pat = re.compile(r'(when\s+)(\d+)(\s*=>\s*instruction_high <= ")[01]{18}(";)')
    low_seen: set[int] = set()
    high_seen: set[int] = set()

    def low_sub(m: re.Match[str]) -> str:
        addr = int(m.group(2))
        low_seen.add(addr)
        value = program[addr] if addr < len(program) else 0
        return f'{m.group(1)}{addr}{m.group(3)}{value:018b}{m.group(4)}'

    def high_sub(m: re.Match[str]) -> str:
        addr = int(m.group(2))
        high_seen.add(addr)
        absolute = 512 + addr
        value = program[absolute] if absolute < len(program) else 0
        return f'{m.group(1)}{addr}{m.group(3)}{value:018b}{m.group(4)}'

    rtl = low_pat.sub(low_sub, rtl)
    rtl = high_pat.sub(high_sub, rtl)
    if low_seen != set(range(512)) or high_seen != set(range(469)):
        raise ValueError(f"ROM coverage mismatch: low={len(low_seen)}, high={len(high_seen)}")
    if len(program) > 981:
        raise ValueError(f"program exceeds 981-word banked ROM: {len(program)}")
    for addr, word in enumerate(program):
        if addr < 512:
            pat = re.compile(rf'when {addr} => instruction_low <= "([01]{{18}})";')
        else:
            pat = re.compile(rf'when {addr-512} => instruction_high <= "([01]{{18}})";')
        match = pat.search(rtl)
        if not match or int(match.group(1), 2) != word:
            raise AssertionError(f"ROM word mismatch at address {addr}")
    return rtl


def transform_rtl(rtl: str) -> str:
    changes = [
        ("subtype word is unsigned(51 downto 0);", "subtype word is unsigned(49 downto 0);", 1, "word width"),
        ("multiply, divide, table_wait, table_base, table_wait_next, table_product, table_finish);",
         "multiply, divide, table_wait, table_base, table_wait_next, table_product, table_finish, variance_sum, variance_add);", 1, "FSM states"),
        ("signal mul_bits : unsigned(25 downto 0) := (others => '0');", "signal mul_bits : unsigned(19 downto 0) := (others => '0');", 1, "multiplier input width"),
        ("signal divide_count : natural range 1 to 52 := 1;", "signal divide_count : natural range 1 to 26 := 1;", 1, "divider counter"),
        ("signal sum_bits : unsigned(52 downto 0);", "signal sum_bits : unsigned(50 downto 0);", 1, "shared adder width"),
        ("sum_right <= mul_word when state = multiply else rhs;", "sum_right <= mul_word when state = multiply or state = variance_sum else rhs;", 1, "adder operand select"),
        ("variable remainder_bit : unsigned(6 downto 0);", "variable remainder_bit : unsigned(6 downto 0);\n\t\tvariable remainder_next : unsigned(5 downto 0);", 1, "divider remainder temporary"),
        ("sum_bits(52 downto 1)", "sum_bits(50 downto 1)", 2, "adder slices"),
        ("acc(51)", "acc(49)", 4, "signed branch bit"),
        ("rhs(25 downto 0)", "rhs(19 downto 0)", 1, "multiplier operand slice"),
        ("divide_count <= 52;", "divide_count <= 26;", 1, "ordinary divider iteration count"),
        ("buffer_word(35 downto 0) & mem_q", "buffer_word(33 downto 0) & mem_q", 1, "50-bit memory read"),
        ("quotient(51)", "quotient(49)", 1, "divider MSB"),
        ("quotient(50 downto 0)", "quotient(48 downto 0)", 2, "divider shift"),
        ("resize(lut_fraction, 26)", "resize(lut_fraction, 20)", 1, "LUT multiplier input"),
    ]
    for old, new, count, label in changes:
        rtl = replace_exact(rtl, old, new, count, label)

    code14_old = """\t\t\t\t\t\twhen 14 =>
\t\t\t\t\t\t\tdivisor <= rhs(6 downto 0);
\t\t\t\t\t\t\tremainder <= (others => '0');
\t\t\t\t\t\t\tquotient <= acc;
\t\t\t\t\t\t\tdivide_count <= 26;
\t\t\t\t\t\t\tstate <= divide;
"""
    code14 = """\t\t\t\t\t\twhen 14 =>
\t\t\t\t\t\t\tdivisor <= rhs(6 downto 0);
\t\t\t\t\t\t\tremainder <= (others => '0');
\t\t\t\t\t\t\tquotient <= shift_left(acc, 24);
\t\t\t\t\t\t\tdivide_count <= 26;
\t\t\t\t\t\t\tvariance_phase_reg <= v_idle;
\t\t\t\t\t\t\tstate <= divide;
"""
    if rtl.count(code14_old) != 1:
        raise ValueError("ordinary divide opcode block not found exactly once")
    rtl = rtl.replace(code14_old, code14, 1)
    code18 = code14.replace("when 14 =>", "when 18 =>").replace(
        "\t\t\t\t\t\t\tvariance_phase_reg <= v_idle;",
        "\t\t\t\t\t\t\tvariance_phase_reg <= v_div_sum;").replace(
        "\t\t\t\t\t\t\tquotient <= shift_left(acc, 24);",
        "\t\t\t\t\t\t\tmul_word <= acc; -- preserve S for S+r\n\t\t\t\t\t\t\tquotient <= shift_left(acc, 24);").replace(
        "\t\t\t\t\t\t\tstate <= divide;",
        "\t\t\t\t\t\t\treturn_to_table <= false;\n\t\t\t\t\t\t\tstate <= divide;")
    rtl = rtl.replace(code14, code14 + code18, 1)

    phase_decl = "\ttype variance_phase_type is (v_idle, v_div_sum, v_mul_main, v_mul_residual, v_div_residual);\n\tsignal variance_phase_reg : variance_phase_type := v_idle;"
    rtl = replace_exact(
        rtl, "\tsignal divide_count : natural range 1 to 26 := 1;",
        "\tsignal divide_count : natural range 1 to 26 := 1;\n" + phase_decl,
        1, "variance phase declaration")

    old_mul = """\t\t\t\twhen multiply =>
\t\t\t\t\tif mul_bits = 0 then
\t\t\t\t\t\tif return_to_table then state <= table_finish;
\t\t\t\t\t\telse state <= fetch; end if;
\t\t\t\t\telse
\t\t\t\t\t\tif mul_bits(0) = '1' then acc <= sum_bits(50 downto 1); end if;
\t\t\t\t\t\tmul_word <= shift_left(mul_word, 1);
\t\t\t\t\t\tmul_bits <= shift_right(mul_bits, 1);
\t\t\t\t\tend if;
"""
    new_mul = """\t\t\t\twhen multiply =>
\t\t\t\t\tif mul_bits = 0 then
\t\t\t\t\t\tif variance_phase_reg = v_mul_main then
\t\t\t\t\t\t\trhs <= acc; -- save q*(S+r)
\t\t\t\t\t\t\tmul_word <= resize(remainder, word'length);
\t\t\t\t\t\t\tmul_bits <= resize(remainder, 20);
\t\t\t\t\t\t\tacc <= (others => '0');
\t\t\t\t\t\t\tvariance_phase_reg <= v_mul_residual;
\t\t\t\t\t\t\tstate <= multiply;
\t\t\t\t\t\telsif variance_phase_reg = v_mul_residual then
\t\t\t\t\t\t\tquotient <= shift_left(acc, 38); -- r*r is at most 12 bits
\t\t\t\t\t\t\tremainder <= (others => '0');
\t\t\t\t\t\t\tdivide_count <= 12;
\t\t\t\t\t\t\tvariance_phase_reg <= v_div_residual;
\t\t\t\t\t\t\tstate <= divide;
\t\t\t\t\t\telsif return_to_table then state <= table_finish;
\t\t\t\t\t\telse state <= fetch; end if;
\t\t\t\t\telse
\t\t\t\t\t\tif mul_bits(0) = '1' then acc <= sum_bits(50 downto 1); end if;
\t\t\t\t\t\tmul_word <= shift_left(mul_word, 1);
\t\t\t\t\t\tmul_bits <= shift_right(mul_bits, 1);
\t\t\t\t\tend if;
"""
    rtl = replace_exact(rtl, old_mul, new_mul, 1, "multiply state machine")

    old_div = """\t\t\t\twhen divide =>
\t\t\t\t\tremainder_bit := remainder & quotient(49);
\t\t\t\t\tif remainder_bit >= divisor then
\t\t\t\t\t\tremainder <= resize(remainder_bit - divisor, 6);
\t\t\t\t\t\tcombined := quotient(48 downto 0) & '1';
\t\t\t\t\telse
\t\t\t\t\t\tremainder <= resize(remainder_bit, 6);
\t\t\t\t\t\tcombined := quotient(48 downto 0) & '0';
\t\t\t\t\tend if;
\t\t\t\t\tquotient <= combined;
\t\t\t\t\tif divide_count = 1 then
\t\t\t\t\t\tacc <= combined;
\t\t\t\t\t\tstate <= fetch;
\t\t\t\t\telse
\t\t\t\t\t\tdivide_count <= divide_count - 1;
\t\t\t\t\tend if;
"""
    new_div = """\t\t\t\twhen divide =>
\t\t\t\t\tremainder_bit := remainder & quotient(49);
\t\t\t\t\tif remainder_bit >= divisor then
\t\t\t\t\t\tremainder_next := resize(remainder_bit - divisor, 6);
\t\t\t\t\t\tcombined := quotient(48 downto 0) & '1';
\t\t\t\t\telse
\t\t\t\t\t\tremainder_next := resize(remainder_bit, 6);
\t\t\t\t\t\tcombined := quotient(48 downto 0) & '0';
\t\t\t\t\tend if;
\t\t\t\t\tremainder <= remainder_next;
\t\t\t\t\tquotient <= combined;
\t\t\t\t\tif divide_count = 1 then
\t\t\t\t\t\tif variance_phase_reg = v_div_sum then
\t\t\t\t\t\t\tacc <= resize(remainder_next, word'length);
\t\t\t\t\t\t\tstate <= variance_sum;
\t\t\t\t\t\telsif variance_phase_reg = v_div_residual then
\t\t\t\t\t\t\tacc <= resize(combined(11 downto 0), word'length);
\t\t\t\t\t\t\tstate <= variance_add;
\t\t\t\t\t\telse
\t\t\t\t\t\t\tacc <= resize(combined(25 downto 0), word'length);
\t\t\t\t\t\t\tstate <= fetch;
\t\t\t\t\t\tend if;
\t\t\t\t\telse
\t\t\t\t\t\tdivide_count <= divide_count - 1;
\t\t\t\t\tend if;
"""
    rtl = replace_exact(rtl, old_div, new_div, 1, "divider state machine")

    variance_states = """\t\t\t\twhen variance_sum =>
\t\t\t\t\tmul_word <= sum_bits(50 downto 1); -- S+r
\t\t\t\t\tmul_bits <= quotient(19 downto 0); -- q = floor(S/n), 20 bits
\t\t\t\t\tacc <= (others => '0');
\t\t\t\t\tvariance_phase_reg <= v_mul_main;
\t\t\t\t\tstate <= multiply;
\t\t\t\twhen variance_add =>
\t\t\t\t\tacc <= sum_bits(50 downto 1); -- q*(S+r) + floor(r*r/n)
\t\t\t\t\tvariance_phase_reg <= v_idle;
\t\t\t\t\tstate <= fetch;
"""
    rtl = replace_exact(
        rtl, "\t\t\t\twhen table_wait => state <= table_base;",
        variance_states + "\t\t\t\twhen table_wait => state <= table_base;",
        1, "variance FSM states")

    rtl = replace_exact(
        rtl, "state <= idle;\n\t\t\t\tpc <= (others => '0');",
        "state <= idle;\n\t\t\t\tvariance_phase_reg <= v_idle;\n\t\t\t\tpc <= (others => '0');",
        1, "cancel/reset phase cleanup")

    forbidden = [
        "unsigned(51 downto 0)", "unsigned(52 downto 0)",
        "sum_bits(52 downto 1)", "acc(51)", "quotient(51)",
        "quotient(50 downto 0)", "mul_bits <= rhs(25 downto 0)",
        "resize(lut_fraction, 26)", "divide_count <= 52",
    ]
    for token in forbidden:
        if token in rtl:
            raise AssertionError(f"stale wide datapath token: {token}")
    return rtl


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rtl", required=True, type=Path)
    parser.add_argument("--assembler", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--output-assembler", required=True, type=Path)
    args = parser.parse_args()

    assembler_text = transform_assembler(args.assembler.read_text(encoding="utf-8"))
    args.output_assembler.parent.mkdir(parents=True, exist_ok=True)
    args.output_assembler.write_text(assembler_text, encoding="utf-8", newline="\n")
    namespace = runpy.run_path(str(args.output_assembler), run_name="qr50_assembler")
    program = list(namespace["rom_words"]())
    allocated = namespace["allocated"]
    if allocated > 768 or len(program) > 981:
        raise ValueError(f"resource overflow: {allocated} scratch words, {len(program)} ROM words")

    rtl = patch_rom(args.rtl.read_text(encoding="ascii"), program)
    rtl = transform_rtl(rtl)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rtl, encoding="ascii", newline="\n")
    print(f"Generated {len(program)} microcode words; scratch allocation {allocated}/768")
    print("Exact Q16 variance identity applied; 50-bit word, 20-bit multiplier, 26/12-cycle divider")
    print("Q16 objective, elbow and natural-gap semantics are unchanged")


if __name__ == "__main__":
    main()
