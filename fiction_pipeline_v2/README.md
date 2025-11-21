# Fiction Pipeline v2.0

Automated fiction writing pipeline that transforms a 6,000-word outline into a 50,000+ word novel with 99% character name consistency and perfect timeline continuity.

## Features

- **Hybrid AI Model Strategy**: Claude Sonnet 4.5 for prose, Gemini 2.5 Pro for everything else
- **Scene-Level Validation**: Every scene validated for 7 consistency categories
- **Real-Time Context Updates**: Databases updated after every scene
- **Cost Optimized**: ~$4-5 per complete novel

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up API Keys

Create a `.env` file:

```bash
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=AIza...
AUTHOR_NAME="Your Name"
```

### 3. Prepare Input Files

Place your files in the `input/` directory:

- `story_outline.txt` - Your 6,000-word outline with chapter markers
- `writing_style.txt` - Your writing style guide

### 4. Run the Pipeline

```bash
# Run complete pipeline
python orchestrator.py --full

# Check status
python orchestrator.py --status

# Run specific stage
python orchestrator.py --stage extraction

# Resume from a stage
python orchestrator.py --from-stage generation
```

## Pipeline Stages

1. **Validation** - Validate input files
2. **Extraction** - Extract story elements and build databases
3. **Planning** - Generate chapter and scene plans
4. **Generation** - Generate prose with Claude, validate with Gemini
5. **Polish** - Edit and final validation
6. **Assembly** - Assemble manuscript and generate reports

## Output

Final output in `output/final_manuscript/`:

- `[title]_complete.docx` - Complete novel
- `generation_report.html` - Statistics and metrics
- `character_reference.json` - Character guide
- `timeline.json` - Story timeline

## Configuration

Main configuration in `config/pipeline_config.yaml`:

```yaml
story_metadata:
  title: "Your Novel Title"
  target_word_count: 50000

stage_config:
  10_generation:
    words_per_scene: 800
    max_retries: 2
```

## Cost Estimate

- **Claude** (prose only): ~$3.50
- **Gemini** (all other tasks): ~$0.50
- **Total**: ~$4.00 per novel

## Requirements

- Python 3.8+
- Anthropic API key
- Google API key

## Project Structure

```
fiction_pipeline_v2/
├── orchestrator.py          # Main entry point
├── config/                  # Configuration files
├── input/                   # Input files
├── database/                # Generated databases
├── output/                  # Generated content
├── scripts/                 # Pipeline scripts
└── modules/                 # Reusable modules
```

## License

MIT
