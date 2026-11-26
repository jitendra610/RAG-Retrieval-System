from pathlib import Path

from app.ingestion.extract import extract


def main():

    # Replace with your actual local PDF path
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    pdf_path = PROJECT_ROOT / "data" / "abc.pdf"

    if not pdf_path.exists():
        raise FileNotFoundError(pdf_path)

    data = pdf_path.read_bytes()

    blocks = extract(
        filename=pdf_path.name,
        data=data,
    )

    print("Total extracted blocks:", len(blocks))

    for index, block in enumerate(blocks):

        print("\n" + "=" * 60)

        print("Block:", index)
        print("Kind:", block.kind)
        print("Page:", block.page_number)
        print("Source:", block.source)

        print("Text:")
        print(block.text[:1000])


if __name__ == "__main__":
    main()