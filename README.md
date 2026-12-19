Check one saved Australian Business Number with the published modulus 89 weights.

![Checks](https://github.com/bde-labs/abn-check/actions/workflows/checks.yml/badge.svg)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/abn-check abn-check samples/clean.txt
```

```sh
pipx install git+https://github.com/bde-labs/abn-check
```

```sh
python3 -B -m abn_check samples/clean.txt
```

```text
abn 51824753556
```

## What it checks

The file must contain one 11-digit number, either unspaced or grouped as 2, 3, 3, and 3 digits with single spaces. One trailing LF is allowed. The tool checks the published modulus 89 checksum.

## Scope and non-goals

The tool does not contact a register or report whether a business is active. It does not check ACN, GST, business names, or payment-reference weights.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before contributing.
