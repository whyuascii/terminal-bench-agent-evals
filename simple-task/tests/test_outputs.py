"""
Tests that verify the log analyzer produces correct output.

This file will be copied to /tests/test_outputs.py and run by /tests/test.sh.
"""

import json
import os


def test_report_file_exists():
    """Test that report.json was created at the correct path."""
    assert os.path.exists("/app/report.json"), (
        "report.json not found at /app/report.json"
    )


def test_report_is_valid_json():
    """Test that the report is valid JSON with expected keys."""
    with open("/app/report.json") as f:
        report = json.load(f)
    assert "total_requests" in report
    assert "status_code_counts" in report
    assert "top_3_ips" in report


def test_total_requests():
    """Test that total request count is correct."""
    with open("/app/report.json") as f:
        report = json.load(f)
    assert report["total_requests"] == 10, (
        f"Expected 10 total requests, got {report['total_requests']}"
    )


def test_status_code_counts():
    """Test that status code counts are correct."""
    with open("/app/report.json") as f:
        report = json.load(f)
    expected = {"200": 6, "302": 1, "404": 1, "403": 1, "500": 1}
    assert report["status_code_counts"] == expected, (
        f"Expected {expected}, got {report['status_code_counts']}"
    )


def test_top_3_ips_correct():
    """Test that top 3 IPs are correct and in descending order by count."""
    with open("/app/report.json") as f:
        report = json.load(f)
    top_3 = report["top_3_ips"]
    assert len(top_3) == 3, f"Expected 3 top IPs, got {len(top_3)}"
    assert top_3[0] == ["192.168.1.1", 4], f"Expected ['192.168.1.1', 4], got {top_3[0]}"
    assert top_3[1] == ["192.168.1.2", 3], f"Expected ['192.168.1.2', 3], got {top_3[1]}"
    assert top_3[2] == ["10.0.0.5", 2], f"Expected ['10.0.0.5', 2], got {top_3[2]}"
