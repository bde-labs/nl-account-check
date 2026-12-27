import ast
import hashlib
import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from nl_account_check.account import judge

ROOT = Path(__file__).resolve().parent.parent
CLEAN = "nl-account-check 0417164300\n"
HELP = "nl-account-check checks one saved Dutch account number.\n\nusage: nl-account-check <file>\n"


def command(*args, module="nl_account_check", env=None):
    return subprocess.run([sys.executable, "-B", "-m", module, *args], cwd=ROOT,
                          capture_output=True, text=True, env=env)


def products(data):
    return [int(digit) * weight for digit, weight in zip(data, range(10, 0, -1))]


class AccountTests(unittest.TestCase):
    def assert_judge(self, data, status, output):
        self.assertEqual(judge(data), (status, output))

    def assert_command(self, args, status, output, stderr="", **kwargs):
        result = command(*args, **kwargs)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (status, output, stderr))

    def test_clean_sample_file(self):
        self.assert_command(["samples/clean.txt"], 0, CLEAN)

    def test_traditional_sample_file(self):
        self.assert_command(["samples/traditional.txt"], 0, CLEAN)

    def test_whole_products_on_printed_example(self):
        values = products("0417164300")
        self.assertEqual(values, [0, 36, 8, 49, 6, 30, 16, 9, 0, 0])
        self.assertEqual((sum(values), sum(values) % 11), (154, 0))
        folded = sum((value - 1) % 9 + 1 if value else 0 for value in values)
        self.assertEqual((folded, folded % 11), (46, 2))
        self.assert_judge(b"0417164300", 0, CLEAN)

    def test_whole_products_not_digit_sums(self):
        values = products("0010000054")
        self.assertEqual((sum(values), sum(values) % 11), (22, 0))
        self.assertEqual((sum(values) - 9, (sum(values) - 9) % 11), (13, 2))
        self.assert_judge(b"0010000054", 0, "nl-account-check 0010000054\n")

    def test_failing_sample_file(self):
        self.assert_command(["samples/failing.txt"], 1, "error bad-check\n")

    def test_postbank_sample_file(self):
        self.assert_command(["samples/postbank.txt"], 1, "error bad-type\n")

    def test_success_prints_canonical_not_raw(self):
        status, output = judge(b"41 71 64 300")
        self.assertEqual((status, output), (0, CLEAN))
        self.assertNotIn("41 71 64 300", output)

    def test_error_does_not_echo_input(self):
        self.assertNotIn("MARKERVALUE", judge(b"0417164300MARKERVALUE")[1])
        self.assertNotIn("0417164301", judge(b"0417164301")[1])

    def test_stdout_codes_are_closed(self):
        cases = [b"0417164300", b"0417164301", b"54321", b"", b"A", b"1" * 65]
        expected = [CLEAN] + ["error " + code + "\n" for code in
                              ("bad-check", "bad-type", "bad-length", "bad-char", "too-large")]
        self.assertEqual([judge(case)[1] for case in cases], expected)

    def test_unreadable_missing(self):
        self.assert_command(["samples/missing-name.txt"], 1, "error unreadable\n")

    def test_unreadable_directory(self):
        self.assert_command(["samples"], 1, "error unreadable\n")

    def test_usage_no_args(self):
        self.assert_command([], 2, "", "usage: nl-account-check <file>\n")

    def test_usage_extra_arg(self):
        self.assert_command(["a", "b"], 2, "", "usage: nl-account-check <file> a b\n")

    def test_usage_unknown_flag(self):
        self.assert_command(["--nope"], 2, "", "usage: nl-account-check <file> --nope\n")

    def test_usage_newline_in_argument(self):
        arg = "--bad\nflag"
        self.assert_command([arg], 2, "", "usage: nl-account-check <file> " + json.dumps(arg)[1:-1] + "\n")

    def test_help_columns(self):
        for width in ("40", "80"):
            result = command("--help", env={"COLUMNS": width})
            self.assertEqual((result.returncode, result.stderr), (0, ""))
            self.assertEqual(result.stdout.split(), HELP.split())
            self.assertEqual(result.stdout, HELP)

    def test_help_short_flag(self):
        self.assert_command(["-h"], 0, HELP)

    def test_dash_filename_is_not_usage(self):
        self.assert_command(["-"], 1, "error unreadable\n")

    def test_module_main(self):
        self.assert_command(["samples/clean.txt"], 0, CLEAN)

    def test_module_cli(self):
        self.assert_command(["samples/clean.txt"], 0, CLEAN, module="nl_account_check.cli")

    def test_import_allowlist(self):
        allowed = {"json", "os", "sys", "nl_account_check", "nl_account_check.account", "nl_account_check.cli"}
        for path in (ROOT / "nl_account_check").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Import):
                    self.assertTrue(all(alias.name in allowed for alias in node.names))
                elif isinstance(node, ast.ImportFrom):
                    self.assertEqual(node.level, 0)
                    self.assertIn(node.module, allowed)

    def test_pyproject_fields(self):
        data = (ROOT / "pyproject.toml").read_text()
        description = "Check one saved Dutch account number with the 11-proof and reject a Postbank number."
        self.assertEqual(len(description), 84)
        self.assertLess(len(description), 140)
        for value in ('name = "nl-account-check"', 'requires-python = ">=3.9"', 'license = "MIT"',
                      '"setuptools>=77"', 'nl-account-check = "nl_account_check.cli:main"',
                      'Homepage = "https://github.com/bde-labs/nl-account-check"',
                      'Repository = "https://github.com/bde-labs/nl-account-check"',
                      'packages = ["nl_account_check"]', description):
            self.assertIn(value, data)

    def test_readme_sections(self):
        data = (ROOT / "README.md").read_text()
        self.assertTrue(data.startswith("Check one saved Dutch account number with the 11-proof, and reject a Postbank number."))
        self.assertFalse(data.startswith("Run python3"))
        for value in ("https://github.com/bde-labs/nl-account-check/actions/workflows/checks.yml/badge.svg",
                      "uvx --from git+https://github.com/bde-labs/nl-account-check nl-account-check samples/clean.txt",
                      "pipx install git+https://github.com/bde-labs/nl-account-check",
                      "python3 -B -m nl_account_check samples/clean.txt", CLEAN.strip(),
                      "## What it checks", "## Scope and non-goals", "## Contributing"):
            self.assertIn(value, data)

    def test_samples_match(self):
        for name, data in {"clean": b"0417164300\n", "traditional": b"41 71 64 300\n",
                           "failing": b"0417164301\n", "postbank": b"0000054321\n"}.items():
            self.assertEqual((ROOT / "samples" / (name + ".txt")).read_bytes(), data)

    def test_fuzz_seeded_no_crash(self):
        rng = random.Random(3227)
        errors = {"error " + code + "\n" for code in ("bad-check", "bad-type", "bad-length", "bad-char", "too-large")}
        for _ in range(200):
            data = bytes(rng.randrange(256) for _ in range(rng.randrange(66)))
            status, output = judge(data)
            if status == 0:
                self.assertRegex(output, r"^nl-account-check [0-9]{10}\n$")
            else:
                self.assertEqual(status, 1)
                self.assertIn(output, errors)

    def test_output_md5(self):
        cases = [(b"0417164300", "5466481089bac31f0fe1377864403c80"),
                 (b"10000003", "faf2deec2a1413373cc1236447fc41c6"),
                 (b"0417164301", "de7b50bd37fe82697068743acd95f631"),
                 (b"5", "215c698f4811a2a2b496e40ba5dfe70e"),
                 (b"", "2cb2171f55a9298af15610676dccb6bf"),
                 (b"A", "28cb02d3cdfee6fee6925c2200b23312"),
                 (b"1" * 65, "cfae5a5ed3d6f1cd8f9b0cff613875c8")]
        for data, digest in cases:
            self.assertEqual(hashlib.md5(judge(data)[1].encode()).hexdigest(), digest)
        self.assertEqual(hashlib.md5(command("samples/missing-name.txt").stdout.encode()).hexdigest(), "6c7671a3105004067f7fedbae1e8e249")
        self.assertEqual(hashlib.md5(command("--help").stdout.encode()).hexdigest(), "597b7a313b57779346b55190b5f7baad")
        self.assertEqual(hashlib.md5(command().stderr.encode()).hexdigest(), "16173e68668389545d57e73065e323c8")

    def test_clean_electronic_example(self):
        self.assert_judge(b'0417164300', 0, 'nl-account-check 0417164300\n')

    def test_traditional_spaces(self):
        self.assert_judge(b'41 71 64 300', 0, 'nl-account-check 0417164300\n')

    def test_correct_grouped_spaces(self):
        self.assert_judge(b'041 71 64 300', 0, 'nl-account-check 0417164300\n')

    def test_points(self):
        self.assert_judge(b'041.71.64.300', 0, 'nl-account-check 0417164300\n')

    def test_hyphens(self):
        self.assert_judge(b'041-71-64-300', 0, 'nl-account-check 0417164300\n')

    def test_mixed_separators(self):
        self.assert_judge(b'041 71.64-300', 0, 'nl-account-check 0417164300\n')

    def test_leading_and_trailing_blanks(self):
        self.assert_judge(b' 0417164300 ', 0, 'nl-account-check 0417164300\n')

    def test_nine_digits_pad(self):
        self.assert_judge(b'417164300', 0, 'nl-account-check 0417164300\n')

    def test_eight_digits_pad(self):
        self.assert_judge(b'10000003', 0, 'nl-account-check 0010000003\n')

    def test_published_0540427152(self):
        self.assert_judge(b'0540427152', 0, 'nl-account-check 0540427152\n')

    def test_published_0622802259(self):
        self.assert_judge(b'0622802259', 0, 'nl-account-check 0622802259\n')

    def test_published_0123456789(self):
        self.assert_judge(b'0123456789', 0, 'nl-account-check 0123456789\n')

    def test_sum_eleven_1000000001(self):
        self.assert_judge(b'1000000001', 0, 'nl-account-check 1000000001\n')

    def test_bad_check_0417164301(self):
        self.assert_judge(b'0417164301', 1, 'error bad-check\n')

    def test_bad_check_remainder_ten(self):
        self.assert_judge(b'1000000000', 1, 'error bad-check\n')

    def test_bad_check_leftmost_weight(self):
        self.assert_judge(b'1417164300', 1, 'error bad-check\n')

    def test_postbank_three_zeros_even_when_remainder_zero(self):
        self.assert_judge(b'0000054321', 1, 'error bad-type\n')

    def test_postbank_three_zeros_beats_bad_check(self):
        self.assert_judge(b'0000054322', 1, 'error bad-type\n')

    def test_short_five_digits_not_padded(self):
        self.assert_judge(b'54321', 1, 'error bad-type\n')

    def test_one_digit_bad_type(self):
        self.assert_judge(b'5', 1, 'error bad-type\n')

    def test_seven_digits_bad_type(self):
        self.assert_judge(b'5432100', 1, 'error bad-type\n')

    def test_seven_zeros_bad_type(self):
        self.assert_judge(b'0000000', 1, 'error bad-type\n')

    def test_eight_digits_that_pad_to_postbank(self):
        self.assert_judge(b'00543210', 1, 'error bad-type\n')

    def test_nine_digits_that_pad_to_postbank(self):
        self.assert_judge(b'000054321', 1, 'error bad-type\n')

    def test_empty_bad_length(self):
        self.assert_judge(b'', 1, 'error bad-length\n')

    def test_lone_lf_bad_length(self):
        self.assert_judge(b'\n', 1, 'error bad-length\n')

    def test_separators_only_bad_length(self):
        self.assert_judge(b' .-- ', 1, 'error bad-length\n')

    def test_eleven_digits_bad_length(self):
        self.assert_judge(b'04171643000', 1, 'error bad-length\n')

    def test_eleven_digits_with_separators_bad_length(self):
        self.assert_judge(b'0417 1643 000', 1, 'error bad-length\n')

    def test_bad_char_letter(self):
        self.assert_judge(b'0417164300A', 1, 'error bad-char\n')

    def test_bad_char_comma(self):
        self.assert_judge(b'0417,164300', 1, 'error bad-char\n')

    def test_bad_char_tab(self):
        self.assert_judge(b'0417164300\t', 1, 'error bad-char\n')

    def test_bad_char_cr(self):
        self.assert_judge(b'0417164300\r\n', 1, 'error bad-char\n')

    def test_bad_char_second_lf(self):
        self.assert_judge(b'0417164300\n\n', 1, 'error bad-char\n')

    def test_bad_char_non_ascii_digit(self):
        self.assert_judge(b'041716430\xef\xbc\x90', 1, 'error bad-char\n')

    def test_bad_char_before_length(self):
        self.assert_judge(b'X04171643000', 1, 'error bad-char\n')

    def test_nul_bad_char(self):
        self.assert_judge(b'0417164300\x00', 1, 'error bad-char\n')

    def test_too_large_65_bytes(self):
        self.assert_judge(b'11111111111111111111111111111111111111111111111111111111111111111', 1, 'error too-large\n')

    def test_exactly_64_bytes_is_bad_length(self):
        self.assert_judge(b'1111111111111111111111111111111111111111111111111111111111111111', 1, 'error bad-length\n')

    def test_too_large_beats_bad_char(self):
        self.assert_judge(b'XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX', 1, 'error too-large\n')

    def test_trailing_lf_accepted(self):
        self.assert_judge(b'0417164300\n', 0, 'nl-account-check 0417164300\n')

    def test_no_trailing_lf_accepted(self):
        self.assert_judge(b'0417164300', 0, 'nl-account-check 0417164300\n')

    def test_blank_before_lf(self):
        self.assert_judge(b'0417164300 \n', 0, 'nl-account-check 0417164300\n')
