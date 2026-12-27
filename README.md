Check one saved Dutch account number with the 11-proof, and reject a Postbank number.

[![Checks](https://github.com/bde-labs/nl-account-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/nl-account-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run directly with uvx:

```sh
uvx --from git+https://github.com/bde-labs/nl-account-check nl-account-check samples/clean.txt
```

Or install with pipx:

```sh
pipx install git+https://github.com/bde-labs/nl-account-check
```

From a checkout, run:

```sh
python3 -B -m nl_account_check samples/clean.txt
```

Output:

```text
nl-account-check 0417164300
```

A failing saved number prints an error and exits 1:

```sh
python3 -B -m nl_account_check samples/failing.txt
```

```text
error bad-check
```

Exit 0 means the canonical 10-digit form is valid. Exit 1 means the saved text was read and rejected. Exit 2 means the command line was not one file path.

## What it checks

The register is ECBS TR 201, February 2007, the Netherlands domestic account chapter. All financial institutions use 10 numeric digits. The last digit is part of the number. Points, hyphens, and blanks are separators. A nine-digit writing gains one zero on the left. An eight-digit writing gains two. One through seven digits are a Postbank number, and so is a 10-digit form whose first three digits are zeros. Postbank numbers are not validated. Every other number is multiplied from the right by weights 1 through 10, and the sum of those products must be divisible by 11. Products stay whole: 4 times 9 is 36, not 9.

| Result | Meaning |
| --- | --- |
| ten-digit form | The saved number passed. The command prints that form. |
| bad-type | Postbank: 1 to 7 digits, or the first three digits are zeros. |
| bad-check | The weighted sum is not divisible by 11. |
| bad-length | No digits remain, or more than 10 digits remain. |
| bad-char | A byte other than a digit, a point, a hyphen, or a blank. |
| too-large | The saved file is longer than 64 bytes. |
| unreadable | The path could not be read. |

The printed electronic example `0417164300` has products 0, 36, 8, 49, 6, 30, 16, 9, 0, and 0. The sum is 154, and 154 divided by 11 leaves remainder 0. Folding those products into single digits would total 46 and would reject this example, so the checker does not fold them.

## Scope and non-goals

This checks one saved domestic account number offline. It does not look up a bank, and it does not route a payment. It does not accept an IBAN. Letters are a character error. It does not keep a list of bank codes. A weight order from the left accepts the same 10-digit strings, because each left-hand weight is congruent to the negative of the right-hand weight modulo 11. The checker still multiplies from the right.

## Contributing

Issues, extra fixtures, and pull requests are welcome. A fixture must be synthetic or taken from the published examples in the register. Please do not send a real customer account number. Run `bash check` from this directory. It needs Python 3.9 or newer and the standard library only.
