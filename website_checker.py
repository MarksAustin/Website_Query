import csv
import requests
from datetime import datetime
import os
import sys

try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

try:
    import zstandard as zstd
    ZSTD_AVAILABLE = True
except Exception:
    zstd = None
    ZSTD_AVAILABLE = False


def check_website(url):
    """Check if a website resolves and return status info."""
    try:
        # Prefer common encodings but avoid advertising zstd so servers
        # don't send zstandard-compressed responses where possible.
        headers = {"Accept-Encoding": "gzip, deflate, br"}

        response = requests.get(url, timeout=5, headers=headers, stream=True)

        # If server declares Zstandard compression, try to handle it
        content_encoding = response.headers.get("Content-Encoding", "").lower()
        if "zstd" in content_encoding or "zstandard" in content_encoding:
            if not ZSTD_AVAILABLE:
                return ("Error", "Received zstd-compressed response but 'zstandard' package is not installed")
            try:
                # read raw bytes and attempt decompression to validate frame
                raw = response.content
                dctx = zstd.ZstdDecompressor()
                _ = dctx.decompress(raw)
            except Exception as e:
                return ("Error", f"Zstandard decompress error: {e}")

        return ("OK", response.status_code)
    except requests.exceptions.RequestException as e:
        return ("Error", str(e))


def read_urls_from_csv(input_file):
    """Read a list of URLs from a CSV file."""
    urls = []
    with open(input_file, newline='', encoding='utf-8') as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            if row:
                urls.append(row[0].strip())
    return urls


def write_results_to_csv(results, output_file):
    """Write the results to a new CSV file."""
    with open(output_file, mode='w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["URL", "Status", "Response Code / Error"])
        writer.writerows(results)


def generate_output_filename(base_name="output"):
    """Generate a unique output filename with timestamp."""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return f"{base_name}_{timestamp}.csv"


def is_interactive_terminal():
    """
    Detect if the script is running in a 'safe' terminal.
    VS Code's debug console or redirected outputs often aren't true TTYs.
    """
    return sys.stdout.isatty()


def main():
    input_file = "input.csv"
    output_file = generate_output_filename()

    urls = read_urls_from_csv(input_file)
    total_urls = len(urls)
    results = []

    print(f"Checking {total_urls} websites...\n")

    use_tqdm = TQDM_AVAILABLE and is_interactive_terminal()

    if use_tqdm:
        # Safe tqdm configuration (no dynamic resizing)
        for url in tqdm(urls, desc="Progress", unit="site", dynamic_ncols=False, leave=False):
            status, code_or_error = check_website(url)
            results.append([url, status, code_or_error])
    else:
        # Fallback: simple, robust text updates
        for i, url in enumerate(urls, start=1):
            status, code_or_error = check_website(url)
            results.append([url, status, code_or_error])

            # Only print every 10 URLs or the last one
            if i % 10 == 0 or i == total_urls:
                print(f"Checked {i}/{total_urls} websites...")

    write_results_to_csv(results, output_file)
    print(f"\n✅ Done! Results saved to {output_file}")


if __name__ == "__main__":
    main()
