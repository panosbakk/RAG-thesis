from loaders import load_files

docs = load_files("./DATA", recursive=True)  # ή το path του dataset σου
print(f"\nTotal loaded items: {len(docs)}")

by_type = {}
for d in docs:
    by_type[d["file_type"]] = by_type.get(d["file_type"], 0) + 1
print("By type:", by_type)

if docs:
    print("\n--- Sample item ---")
    print("Source:", docs[0]["source"])
    print("Preview:\n", docs[0]["text"][:400])