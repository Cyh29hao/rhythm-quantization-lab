#!/usr/bin/env python3
"""Generate a banked-memory variant of the SW3 NOBP Q16 fitter.

Only the physical memory organization changes:
- 981 x 18-bit synchronous program ROM -> two synchronous EBR ROM banks (512+469);
- 768 x 16-bit scratch RAM -> three explicit 256 x 16 block-RAM banks.

All ROM words, Q16 arithmetic, microcode and interfaces are preserved.
"""
from __future__ import annotations
import argparse
import re
from pathlib import Path


def transform(src: str) -> str:
    marker = "\t\t\tcase to_integer(pc) is"
    start = src.index(marker)
    end = src.index("\t\t\tend case;", start) + len("\t\t\tend case;")
    block = src[start:end]
    words = {int(a): b for a, b in re.findall(
        r'when (\d+) => instruction <= "([01]{18})";', block)}
    if len(words) != 981 or set(words) != set(range(981)):
        raise ValueError(f"expected ROM addresses 0..980, got {len(words)} entries")

    old_decl = '''\ttype scratch_table is array (0 to 767) of unsigned(15 downto 0);
\tsignal memory : scratch_table;'''
    new_decl = '''\ttype scratch_bank is array (0 to 255) of unsigned(15 downto 0);
\tsignal scratch0, scratch1, scratch2 : scratch_bank;
\tattribute syn_ramstyle : string;
\tattribute syn_ramstyle of scratch0 : signal is "block_ram";
\tattribute syn_ramstyle of scratch1 : signal is "block_ram";
\tattribute syn_ramstyle of scratch2 : signal is "block_ram";'''
    if src.count(old_decl) != 1:
        raise ValueError("scratch array declaration not found exactly once")
    src = src.replace(old_decl, new_decl, 1)

    old_rom_decl = '''\tsignal instruction : std_logic_vector(17 downto 0);
\tattribute syn_romstyle : string;
\tattribute syn_romstyle of instruction : signal is "EBR";'''
    new_rom_decl = '''\tsignal instruction : std_logic_vector(17 downto 0);
\tsignal instruction_low, instruction_high : std_logic_vector(17 downto 0);
\tsignal instruction_bank : std_logic := '0';
\tattribute syn_romstyle : string;
\tattribute syn_romstyle of instruction_low : signal is "EBR";
\tattribute syn_romstyle of instruction_high : signal is "EBR";'''
    if src.count(old_rom_decl) != 1:
        raise ValueError("program ROM declaration not found exactly once")
    src = src.replace(old_rom_decl, new_rom_decl, 1)

    old_rw = '''\t\t\tif mem_we = '1' and rst = '0' and cancel = '0' then
\t\t\t\tmemory(to_integer(mem_address)) <= buffer_word(15 downto 0);
\t\t\tend if;
\t\t\tmem_q <= memory(to_integer(mem_address));'''
    new_rw = '''\t\t\tif mem_we = '1' and rst = '0' and cancel = '0' then
\t\t\t\tcase to_integer(mem_address(9 downto 8)) is
\t\t\t\t\twhen 0 => scratch0(to_integer(mem_address(7 downto 0))) <= buffer_word(15 downto 0);
\t\t\t\t\twhen 1 => scratch1(to_integer(mem_address(7 downto 0))) <= buffer_word(15 downto 0);
\t\t\t\t\twhen 2 => scratch2(to_integer(mem_address(7 downto 0))) <= buffer_word(15 downto 0);
\t\t\t\t\twhen others => null;
\t\t\t\tend case;
\t\t\tend if;
\t\t\tcase to_integer(mem_address(9 downto 8)) is
\t\t\t\twhen 0 => mem_q <= scratch0(to_integer(mem_address(7 downto 0)));
\t\t\t\twhen 1 => mem_q <= scratch1(to_integer(mem_address(7 downto 0)));
\t\t\t\twhen 2 => mem_q <= scratch2(to_integer(mem_address(7 downto 0)));
\t\t\t\twhen others => mem_q <= (others => '0');
\t\t\tend case;'''
    if src.count(old_rw) != 1:
        raise ValueError("scratch read/write process not found exactly once")
    src = src.replace(old_rw, new_rw, 1)

    # Remove the original monolithic program ROM case.
    start = src.index(marker)
    end = src.index("\t\t\tend case;", start) + len("\t\t\tend case;")
    src = src[:start] + src[end:]

    def rom_process(name: str, offset: int, count: int) -> list[str]:
        lines = ["\tprocess(clk)", "\tbegin", "\t\tif rising_edge(clk) then",
                 "\t\t\tcase to_integer(pc(8 downto 0)) is"]
        for address in range(count):
            lines.append(f'\t\t\t\twhen {address} => {name} <= "{words[offset + address]}";')
        lines += [f"\t\t\t\twhen others => {name} <= (others => '0');",
                  "\t\t\tend case;", "\t\tend if;", "\tend process;"]
        return lines

    rom_lines = rom_process("instruction_low", 0, 512)
    rom_lines += [""] + rom_process("instruction_high", 512, 469)
    rom_lines += ["\tprocess(clk)", "\tbegin", "\t\tif rising_edge(clk) then",
                  "\t\t\tinstruction_bank <= pc(9);", "\t\tend if;", "\tend process;",
                  "\tinstruction <= instruction_low when instruction_bank = '0' else instruction_high;",
                  ""]

    needle = "\tprocess(clk)\n\tbegin\n\t\tif rising_edge(clk) then\n\t\t\tif mem_we"
    if src.count(needle) != 1:
        raise ValueError("main datapath process insertion point not found")
    src = src.replace(needle, "\n".join(rom_lines) + needle, 1)

    if src.count("attribute syn_ramstyle of scratch") != 3:
        raise AssertionError("all scratch banks must be forced to block RAM")
    if src.count("attribute syn_romstyle of instruction_") != 2:
        raise AssertionError("both program ROM banks must be forced to EBR")
    if "memory(to_integer(mem_address))" in src or marker in src:
        raise AssertionError("monolithic memory declaration/reference remains")
    return src


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = transform(args.input.read_text(encoding="ascii"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(result, encoding="ascii", newline="\n")
    print(f"Generated {args.output}: {len(result.splitlines())} lines")
    print("ROM: 512+469 x 18; scratch: 3 x 256 x 16")
    print("All 981 instruction words and the Q16 datapath are preserved")


if __name__ == "__main__":
    main()
