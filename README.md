# Member List Combiner

Combine member CSV files from Patreon and YouTube into one sorted list. Just something i made for personal use a while ago.

## Setup

```bash
pip install pandas
```

## How to Use

1. **Run the program:**
   ```bash
   python run_analysis_GUI.py
   ```
Or you can just double click the bat fiel

2. **Add your CSV files:**
   - Drag and drop files onto the window
   - Or click the box to browse

3. **Click Save** to save to the same folder as this script
   - Or click **Save As...** to choose where to save

## What Works

| Platform | What Your CSV Needs |
|----------|---------------------|
| Patreon | Name, Tier, Patronage Since Date |
| YouTube | Member, Current level, Last update timestamp |

## Shortcuts

- `Ctrl+O` = Add files
- `Ctrl+S` = Save
- `Delete` = Remove selected file

## Output

Contains members grouped by platform and tier, sorted by join date.

---
