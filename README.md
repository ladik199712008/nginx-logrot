# nginx-logrot

Size-based rotation for nginx access logs. Files at or above `--max-bytes` are
gzipped with a UTC timestamp suffix, the live file is truncated in place, and
only the newest `--keep` archives survive the pruning pass.

```sh
python -m logrot.cli --dir /var/log/nginx --max-bytes 10485760 --keep 7
```

Add `--dry-run` to print the plan, or `--json` for machine-readable output.

Source: https://github.com/ladik199712008/nginx-logrot
