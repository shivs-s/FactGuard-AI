import os

# Files to include
extensions = ('.py', '.jsx', '.js', '.json', '.html', '.css')
output_file = "FULL_CODEBASE_BUNDLE.txt"

with open(output_file, "w", encoding="utf-8") as outfile:
    for root, dirs, files in os.walk("."):
        # Skip junk
        if any(x in root for x in ["node_modules", ".venv", ".git", "__pycache__", ".next"]):
            continue
        for file in files:
            if file.endswith(extensions) and file != output_file:
                path = os.path.join(root, file)
                outfile.write(f"\n\n--- FILE: {path} ---\n\n")
                with open(path, "r", encoding="utf-8", errors="ignore") as infile:
                    outfile.write(infile.read())

print(f"Done! Upload {output_file} to AI Studio.")
