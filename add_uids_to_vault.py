import os
import glob
import re

VAULT_DIR = "/home/blebreux/Documents/DND/DND Campaign Notes/DND_Vault"
TARGET_FOLDERS = ["Beastiary", "Magic Items", "NPCs"]

def process_file(filepath):
    # Ignore ledgers just in case
    basename = os.path.basename(filepath)
    if basename in ["NFC_Ledger.md", "Scan_History.md"] or "Template" in basename:
        return
        
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # If it already has an nfc_uid, skip it!
    if re.search(r'^nfc_uid:', content, re.MULTILINE):
        return
        
    # Check if the file has a YAML frontmatter block
    # Matches --- at the start of the file, followed by content, followed by ---
    frontmatter_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
    
    if frontmatter_match:
        # Inject nfc_uid into the existing frontmatter right before the closing ---
        original_frontmatter = frontmatter_match.group(1)
        new_frontmatter = f"---\n{original_frontmatter}\nnfc_uid: \"\"\n---"
        
        new_content = content.replace(frontmatter_match.group(0), new_frontmatter, 1)
    else:
        # File has no frontmatter, prepend a brand new one
        new_content = f"---\nnfc_uid: \"\"\n---\n\n{content}"
        
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print(f"[+] Added blank nfc_uid to: {basename}")

def main():
    print("Starting Vault Batch Update...")
    count = 0
    for folder in TARGET_FOLDERS:
        folder_path = os.path.join(VAULT_DIR, folder)
        md_files = glob.glob(os.path.join(folder_path, "**/*.md"), recursive=True)
        for filepath in md_files:
            process_file(filepath)
            count += 1
            
    print(f"Finished! Scanned {count} files.")

if __name__ == "__main__":
    main()
