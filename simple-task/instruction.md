# Fix the Broken Log Analyzer

You have a Python log analyzer script at `/app/log_analyzer.py` that is supposed to parse an nginx access log at `/app/access.log` and produce a JSON report.

## What the script should do

1. Read the nginx access log file at `/app/access.log`
2. Parse each log line to extract the client IP address and HTTP status code
3. Produce a JSON report saved to `/app/report.json` with the following structure:

```json
{
  "total_requests": <int>,
  "status_code_counts": {
    "<status_code>": <count>,
    ...
  },
  "top_3_ips": [
    ["<ip_address>", <count>],
    ...
  ]
}
```

- `total_requests`: The total number of log entries parsed
- `status_code_counts`: A dictionary mapping each HTTP status code (as a string) to its count
- `top_3_ips`: A list of the top 3 IP addresses by request count, sorted in **descending** order (most requests first). Each entry is a list of `[ip_string, count_int]`.

## Current state

The script exists but has bugs. Debug and fix it so it produces the correct output.

Run the script with: `python3 /app/log_analyzer.py`
