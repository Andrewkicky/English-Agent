# 🇬🇧 English Agent — Local CLI Vocabulary Trainer

A console-based English vocabulary learning application with LLM-powered feedback via LM Studio.

## ✨ Features

- **Minimal friction**: Learn 5-10 words/day with a simple CLI interface
- **LLM feedback**: Semantic answer validation using your local LLM via LM Studio
- **Spaced repetition**: Simple difficulty-based review scheduling
- **Offline-first**: Works entirely locally, no cloud dependencies
- **Flexible input**: Accepts synonyms and descriptions (not just exact matches)
- **Session logging**: Automatic markdown logs of your learning sessions

## 📋 Requirements

- Python 3.10+
- Windows 11 (also works on Linux/macOS)
- LM Studio with a loaded model (e.g., Qwen 2.5 7B Instruct)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
cd english-agent
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
```

### 2. Configure Environment

Copy the example environment file:

```bash
copy .env.example .env  # Windows
# cp .env.example .env  # Linux/macOS
```

Edit `.env` if needed:

```env
# LM Studio API (default settings usually work)
LM_STUDIO_API_BASE=http://localhost:1234/v1
LM_STUDIO_MODEL=qwen3.5-9b-instruct
LM_STUDIO_API_KEY=local-only

# Set to true for testing without LM Studio running
LM_STUDIO_MOCK=false
```

### 3. Start LM Studio

1. Open LM Studio
2. Download a model (e.g., `Qwen/Qwen2.5-7B-Instruct`)
3. Go to **Local Server** tab
4. Click **Start Server** (default port: 1234)

### 4. Migrate Your Words

Place your word lists in the `raw/` folder as `.txt` files:

```
# raw/my_words.txt
lake - озеро
river - река
flight attendant - бортпроводник
```

Then run the migration script:

```bash
python scripts/migrate_txt.py
```

### 5. Start Learning!

```bash
python main.py
```

## 🎮 Usage

### Basic Commands

| Command | Description |
|---------|-------------|
| `начать` | Start a new quiz session |
| `далее` | Get next word |
| `стоп` | Pause session |
| `завершить` | End session and show summary |
| `режим en` | Quiz from English to Russian |
| `режим ru` | Quiz from Russian to English |
| `режим микс` | Mixed mode (default) |
| `статус` | Show word counts by status |
| `добавить` | Add new words in bulk |
| `помощь` | Show help |
| `выход` | Exit application |

### Example Session

```
[English Agent] Loaded 2340 words. Ready for session.

> начать
✅ Session started! Loaded 10 words for review.
Direction: mix

Type 'далее' to get the first word, or 'завершить' to end session.

> далее
[Mode: RU→EN]
Word: озеро
Your translation: lake
✓ Correct!

> далее
[Mode: RU→EN]
Word: разрешение
Your translation: это когда дают добро
🤖 Almost! Correct: "permission".
💡 Example: You need permission to enter.

> завершить
📊 Session complete:
- Reviewed: 12 words
- Learned: 8
- Challenging: 2 (prioritized for next session)
- Tip: Review these words again tomorrow
```

## 📁 Project Structure

```
english-agent/
├── main.py                 # Entry point: CLI loop
├── config.py              # Configuration loading
├── .env.example           # Environment template
├── requirements.txt       # Python dependencies
├── data/
│   └── vocabulary.json    # Your vocabulary database
├── raw/                   # Source TXT files for migration
├── scripts/
│   └── migrate_txt.py     # TXT → JSON converter
├── core/
│   ├── vocabulary.py      # Vocabulary management
│   ├── quiz.py            # Quiz session logic
│   ├── llm_client.py      # LM Studio API wrapper
│   └── logger.py          # Session logging
├── utils/
│   └── text.py            # Text processing utilities
├── logs/                  # Session logs (markdown)
└── README.md             # This file
```

## 🗄️ Vocabulary Format

Each word is stored in `data/vocabulary.json`:

```json
{
  "id": "lake_001",
  "en": "lake",
  "ru": "озеро",
  "status": "learning",
  "hard_direction": "ru_to_en",
  "next_review": "2026-01-16",
  "difficulty": 1,
  "source": "podcast",
  "added_at": "2026-01-15T10:30:00"
}
```

**Fields:**
- `status`: `new`, `learning`, `known`, or `archived`
- `difficulty`: 1-3 (controls review interval: 1→1 day, 2→3 days, 3→7 days)
- `hard_direction`: Which direction you find harder (`en_to_ru` or `ru_to_en`)

## 🤖 LLM Integration

The app uses a two-stage validation process:

1. **Exact match**: Compares normalized input against correct answer
2. **Semantic check**: If no exact match, asks the LLM if the answer is semantically correct

This allows answers like "это там где люди купаются" for "lake" to be accepted with gentle correction.

### Mock Mode

Set `LM_STUDIO_MOCK=true` in `.env` to test without LM Studio running. The mock mode:
- Accepts answers that start with the same 3 letters as the correct answer
- Returns predefined feedback messages
- Useful for testing the UI flow

## 🔧 Customization

### Change Model

Edit `.env`:

```env
LM_STUDIO_MODEL=your-model-name
```

Make sure the model is loaded in LM Studio.

### Adjust Review Intervals

Edit `core/vocabulary.py`, method `_get_review_interval()`:

```python
def _get_review_interval(self, difficulty: int) -> int:
    intervals = {1: 1, 2: 3, 3: 7}  # Change these values
    return intervals.get(difficulty, 1)
```

### Add More Sources

Just add more `.txt` files to the `raw/` folder and run `migrate_txt.py` again. Duplicates are automatically skipped.

## 🐛 Troubleshooting

### LM Studio Connection Failed

**Symptoms:** "LLM API call failed" warnings

**Solutions:**
1. Make sure LM Studio server is running (green indicator)
2. Check that port 1234 is not blocked by firewall
3. Verify model is loaded in LM Studio
4. Try `LM_STUDIO_MOCK=true` to test without LLM

### No Words Available for Review

**Symptoms:** "No more words ready for review!" immediately after starting

**Solutions:**
1. Run `migrate_txt.py` to add words
2. Check that words have `next_review` dates in the past
3. Use `статус` command to see word counts

### Corrupted Vocabulary File

**Symptoms:** "Vocabulary file was corrupted" message

**Solution:**
- A backup is automatically created as `data/vocabulary.json.bak`
- Restore from backup or fix the JSON manually
- Re-run `migrate_txt.py` to rebuild from raw files

### Encoding Issues (Windows)

**Symptoms:** Cyrillic characters display incorrectly

**Solutions:**
1. Ensure your terminal uses UTF-8 encoding
2. In PowerShell: `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8`
3. All files are saved with explicit `encoding="utf-8"`

## 📝 Tips

1. **Daily habit**: Review words every day for best retention
2. **Mark hard directions**: Words you struggle with in one direction will be prioritized
3. **Use descriptions**: Don't worry about exact wording—describe the meaning if you forget the exact word
4. **Check logs**: Session logs in `logs/` help track progress over time

## 🎯 Roadmap (Future Enhancements)

- [ ] Import/export to CSV
- [ ] Word groups/categories
- [ ] Audio pronunciation (via TTS)
- [ ] Statistics dashboard
- [ ] Custom review algorithms

## 📄 License

MIT License — feel free to modify and extend for your needs!

---

**Happy learning! 🚀**
