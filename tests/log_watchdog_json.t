use strict;
use warnings;

use File::Temp qw(tempdir);
use JSON::PP qw(decode_json);
use Test::More;

my $dir = tempdir(CLEANUP => 1);
my $clean = "$dir/clean.log";
my $warn = "$dir/warn.log";
my $error = "$dir/error.log";

write_file($clean, "2026-06-20 10:00:00 INFO all good\n");
write_file($warn, "2026-06-20 10:01:00 WARN request timeout after 5s\n");
write_file($error, "2026-06-20 10:02:00 ERROR NullPointerException in worker\n");

my $script = "v2/scripts/log_watchdog.pl";

my ($clean_exit, $clean_json) = run_watchdog("--json", $clean);
is($clean_exit, 0, "clean log exits zero");
my $clean_summary = decode_json($clean_json);
is($clean_summary->{scanned_files}, 1, "clean log was scanned");
is($clean_summary->{warning_count}, 0, "clean log has no warnings");
is($clean_summary->{error_count}, 0, "clean log has no errors");

my ($warn_exit, $warn_json) = run_watchdog("--json", $warn);
is($warn_exit, 0, "warning-only log exits zero");
my $warn_summary = decode_json($warn_json);
is($warn_summary->{warning_count}, 1, "warning match is counted");
is($warn_summary->{matched_patterns}->{TIMEOUT}, 1, "matched pattern count is emitted");
is($warn_summary->{newest_matching_timestamp}, "2026-06-20 10:01:00", "matching timestamp is emitted");

my ($error_exit, $error_json) = run_watchdog("--json", $error);
is($error_exit, 1, "error log exits non-zero");
my $error_summary = decode_json($error_json);
is($error_summary->{error_count}, 1, "error match is counted");

my ($nofail_exit, $nofail_json) = run_watchdog("--json", "--no-fail", $error);
is($nofail_exit, 0, "--no-fail suppresses non-zero exit");
ok(decode_json($nofail_json)->{error_count}, "--no-fail keeps JSON content");

done_testing();

sub write_file {
    my ($path, $content) = @_;
    open(my $fh, ">", $path) or die "cannot write $path: $!";
    print {$fh} $content;
    close $fh;
}

sub run_watchdog {
    my @args = @_;
    my $cmd = join(" ", "perl", $script, @args);
    my $output = `$cmd`;
    my $exit = $? >> 8;
    return ($exit, $output);
}

