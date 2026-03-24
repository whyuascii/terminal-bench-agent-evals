#!/bin/bash

# Fix Bug 1: Wrong array index for status code (parts[9] is response size, parts[8] is status code)
sed -i 's/parts\[9\]/parts[8]/' /app/log_analyzer.py

# Fix Bug 2: Sort is ascending instead of descending (need reverse=True)
sed -i 's/key=lambda x: x\[1\])/key=lambda x: x[1], reverse=True)/' /app/log_analyzer.py

# Fix Bug 3: Output written to /tmp/report.json instead of /app/report.json
sed -i 's|/tmp/report.json|/app/report.json|' /app/log_analyzer.py

# Run the fixed script
python3 /app/log_analyzer.py
