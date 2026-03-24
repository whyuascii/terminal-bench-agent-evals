import json


def analyze_log(log_path, output_path):
    status_counts = {}
    ip_counts = {}
    total = 0

    with open(log_path) as f:
        for line in f:
            parts = line.split()
            if len(parts) < 10:
                continue

            ip = parts[0]
            status = parts[9]  # Extract the HTTP status code
            total += 1

            status_counts[status] = status_counts.get(status, 0) + 1
            ip_counts[ip] = ip_counts.get(ip, 0) + 1

    # Get top 3 IPs by request count
    sorted_ips = sorted(ip_counts.items(), key=lambda x: x[1])
    top_3 = [[ip, count] for ip, count in sorted_ips[:3]]

    report = {
        "total_requests": total,
        "status_code_counts": status_counts,
        "top_3_ips": top_3
    }

    with open("/tmp/report.json", "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    analyze_log("/app/access.log", "/app/report.json")
