import sys
from pathlib import Path
from pdf2image import convert_from_path
import pytesseract

TEXT_THRESHOLD = 50  # chars below this = flagged as image/diagram page

def get_page_count(pdf_path):
    import subprocess
    result = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True)
    for line in result.stdout.splitlines():
        if line.startswith("Pages:"):
            return int(line.split(":")[1].strip())
    return None

def extract_text_to_file(pdf_path, output_dir=None, dpi=200, batch_size=10):
    pdf_path = Path(pdf_path)

    if output_dir is None:
        output_dir = pdf_path.parent
    else:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / f"{pdf_path.stem}.txt"
    image_index_file = output_dir / f"{pdf_path.stem}_image_pages.txt"

    print(f"  checking: {output_file}", flush=True)
    if output_file.exists():
        print(f"⏭ {pdf_path.name} already extracted, skipping")
        return True

    try:
        total_pages = get_page_count(pdf_path)
        if total_pages is None:
            raise ValueError("Could not get page count")

        config = "--oem 1 --psm 3"
        image_pages = []

        with open(output_file, "w", encoding="utf-8") as f:
            for start in range(1, total_pages + 1, batch_size):
                end = min(start + batch_size - 1, total_pages)
                pages = convert_from_path(pdf_path, dpi=dpi, first_page=start, last_page=end)
                for i, page in enumerate(pages):
                    page_num = start + i
                    text = pytesseract.image_to_string(page, config=config)
                    f.write(f"--- PAGE {page_num} ---\n{text}\n")
                    if len(text.strip()) < TEXT_THRESHOLD:
                        image_pages.append(page_num)
                print(f"  pages {start}-{end}/{total_pages}", flush=True)
                del pages

        if image_pages:
            with open(image_index_file, "w", encoding="utf-8") as f:
                f.write(f"Image/diagram pages in {pdf_path.name}\n")
                f.write(f"Total flagged: {len(image_pages)}\n\n")
                for p in image_pages:
                    f.write(f"Page {p}\n")
            print(f"  → {len(image_pages)} image pages logged in {image_index_file.name}")

        print(f"✓ {pdf_path.name} → {output_file.name}")
        return True

    except Exception as e:
        print(f"✗ {pdf_path.name}: {e}")
        return False

def batch_extract(pdf_dir=".", output_dir=None):
    pdf_dir = Path(pdf_dir)
    pdf_files = list(pdf_dir.glob("*.pdf"))

    if not pdf_files:
        print(f"No PDFs found in {pdf_dir}")
        return

    print(f"Found {len(pdf_files)} PDFs\n")

    success = 0
    failed = 0

    for pdf_file in pdf_files:
        if extract_text_to_file(pdf_file, output_dir):
            success += 1
        else:
            failed += 1

    print(f"\nDone: {success} success, {failed} failed")

if __name__ == "__main__":
    # Usage: python extract_pdfs.py [input_dir] [output_dir]
    input_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None

    batch_extract(input_dir, output_dir)
