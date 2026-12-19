import contextlib
import errno
import io
import os
import stat
import subprocess
import sys
import unittest
from unittest import mock

from abn_check import cli


class Tests(unittest.TestCase):
    def run_main(self, args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cli.main(args)
        return code, stdout.getvalue(), stderr.getvalue()

    def usage(self, args):
        self.assertEqual(self.run_main(args), (2, "", cli.USAGE))

    def verdict(self, raw, code):
        self.assertEqual(cli.evaluate(raw), (1, "error " + code + "\n", ""))

    def passed(self, raw, digits="51824753556"):
        self.assertEqual(cli.evaluate(raw), (0, "abn " + digits + "\n", ""))

    def test_zero_arguments_is_usage(self): self.usage([])
    def test_help_short(self): self.assertEqual(self.run_main(["-h"]), (0, "usage: abn-check <file>\nCheck one saved Australian Business Number.\n", ""))
    def test_help_long(self): self.assertEqual(self.run_main(["--help"]), (0, "usage: abn-check <file>\nCheck one saved Australian Business Number.\n", ""))
    def test_help_with_file_is_usage(self): self.usage(["-h", "file"])
    def test_double_dash_is_usage(self): self.usage(["--"])
    def test_unknown_flag_is_usage(self): self.usage(["--version"])
    def test_embedded_newline_is_one_usage_line(self): self.usage(["--bad\nmore"])
    def test_two_paths_is_usage(self): self.usage(["one", "two"])

    def test_dash_filename(self):
        with mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=stat.S_IFREG)), mock.patch.object(cli.os, "open", return_value=7) as opener, mock.patch.object(cli.os, "read", return_value=b"51824753556") as read, mock.patch.object(cli.os, "close") as close:
            self.assertEqual(self.run_main(["-"]), (0, "abn 51824753556\n", ""))
            opener.assert_called_once_with("-", os.O_RDONLY | os.O_NOFOLLOW)
            read.assert_called_once_with(7, 65)
            close.assert_called_once_with(7)

    def failed_open(self, exception):
        with mock.patch.object(cli.os, "lstat", side_effect=exception):
            self.assertEqual(self.run_main(["file"]), (1, "error unreadable\n", ""))

    def test_missing_path_is_unreadable(self): self.failed_open(FileNotFoundError())
    def test_directory_is_unreadable(self): self.failed_open(IsADirectoryError())
    def test_permission_is_unreadable(self): self.failed_open(PermissionError())

    def test_symlink_does_not_read_target(self):
        with mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=stat.S_IFLNK)), mock.patch.object(cli.os, "open") as opener, mock.patch.object(cli.os, "read") as read:
            self.assertEqual(self.run_main(["file"]), (1, "error symlink\n", ""))
            opener.assert_not_called()
            read.assert_not_called()
        for number, verdict in ((errno.ELOOP, "symlink"), (90 if errno.ELOOP != 90 else 40, "unreadable")):
            with self.subTest(number=number), mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=stat.S_IFREG)), mock.patch.object(cli.os, "open", side_effect=OSError(number, "open failed")), mock.patch.object(cli.os, "read") as read:
                self.assertEqual(self.run_main(["file"]), (1, "error " + verdict + "\n", ""))
                read.assert_not_called()
        with mock.patch.object(cli.errno, "ELOOP", 90):
            for number, verdict in ((90, "symlink"), (40, "unreadable")):
                with self.subTest(arch="mips", number=number), mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=stat.S_IFREG)), mock.patch.object(cli.os, "open", side_effect=OSError(number, "open failed")), mock.patch.object(cli.os, "read") as read:
                    self.assertEqual(self.run_main(["file"]), (1, "error " + verdict + "\n", ""))
                    read.assert_not_called()

    def test_non_regular_is_unreadable(self):
        with mock.patch.object(cli.os, "lstat", return_value=mock.Mock(st_mode=stat.S_IFDIR)), mock.patch.object(cli.os, "open") as opener:
            self.assertEqual(self.run_main(["file"]), (1, "error unreadable\n", ""))
            opener.assert_not_called()

    def test_too_large_65(self): self.verdict(b"A" * 65, "too-large")
    def test_too_large_before_lf(self): self.verdict(b"A" * 64 + b"\n", "too-large")
    def test_too_large_before_allowlist(self): self.verdict(b"51824753556" + b"A" * 54, "too-large")
    def test_64_letters_are_bad_char(self): self.verdict(b"A" * 64, "bad-char")
    def test_64_digits_are_bad_length(self): self.verdict(b"1" * 64, "bad-length")
    def test_published_grouped(self): self.passed(b"51 824 753 556\n")
    def test_published_digits(self): self.passed(b"51824753556\n")
    def test_published_without_lf(self): self.passed(b"51824753556")
    def test_grouped_and_digits_match(self): self.assertEqual(cli.evaluate(b"51 824 753 556\n")[1], cli.evaluate(b"51824753556\n")[1])
    def test_crlf_is_bad_char(self): self.verdict(b"51824753556\r\n", "bad-char")
    def test_double_lf_is_bad_char(self): self.verdict(b"51824753556\n\n", "bad-char")
    def test_last_digit_changed(self): self.verdict(b"51824753557\n", "bad-check")
    def test_grouped_last_digit_changed(self): self.verdict(b"51 824 753 557\n", "bad-check")
    def test_sum_zero_passes(self):
        self.passed(b"10000000000\n", "10000000000")
        self.assertTrue(cli.is_multiple_of_89(-89))
        self.assertFalse(cli.is_multiple_of_89(-10))
    def test_first_digit_zero_passes(self): self.passed(b"00000000019\n", "00000000019")
    def test_all_zero_is_bad_check(self): self.verdict(b"00000000000\n", "bad-check")
    def test_hyphen_is_bad_char(self): self.verdict(b"51-824-753-556\n", "bad-char")
    def test_letter_is_bad_char(self): self.verdict(b"5182475355A\n", "bad-char")
    def test_unicode_digit_is_bad_char(self): self.verdict(b"5182475355" + "١".encode(), "bad-char")
    def test_tab_is_bad_char(self): self.verdict(b"51824753556\t", "bad-char")
    def test_zero_byte_is_bad_char(self): self.verdict(b"5182475355" + bytes([0]), "bad-char")
    def test_letter_beats_length(self): self.verdict(b"123456789A", "bad-char")
    def test_wrong_groups_is_bad_char(self): self.verdict(b"5 182 475 3556", "bad-char")
    def test_double_space_is_bad_char(self): self.verdict(b"51  824 753 556", "bad-char")
    def test_leading_space_is_bad_char(self): self.verdict(b" 51824753556", "bad-char")
    def test_trailing_space_is_bad_char(self): self.verdict(b"51824753556 ", "bad-char")
    def test_short_grouped_is_bad_char(self): self.verdict(b"51 824 753 55", "bad-char")
    def test_empty_is_bad_length(self): self.verdict(b"", "bad-length")
    def test_only_lf_is_bad_length(self): self.verdict(b"\n", "bad-length")
    def test_ten_digits_is_bad_length(self): self.verdict(b"1" * 10, "bad-length")
    def test_twelve_digits_is_bad_length(self): self.verdict(b"1" * 12, "bad-length")
    def test_error_does_not_echo_digits(self): self.verdict(b"51824753557", "bad-check")

    def subprocess_samples(self, module):
        for path, code, stdout in [("samples/clean.txt", 0, "abn 51824753556\n"), ("samples/failing.txt", 1, "error bad-check\n")]:
            result = subprocess.run([sys.executable, "-B", "-m", module, path], capture_output=True, text=True, check=False)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (code, stdout, ""))

    def test_subprocess_module(self): self.subprocess_samples("abn_check")
    def test_subprocess_module_cli(self): self.subprocess_samples("abn_check.cli")
