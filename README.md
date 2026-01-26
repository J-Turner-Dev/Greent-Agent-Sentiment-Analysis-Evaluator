# Green Agent: Sentiment Analysis Benchmark

A benchmark evaluator that tests sentiment analysis agents on 26 diverse topics with verified ground truth data.

## How It Works

### 1. Assessment Setup

- Receives assessment request with purple agent URL
- Loads test suite (Quick: 5 topics, Standard: 10, Full: 26)
- Initializes evaluation tracking

### 2. Test Execution

For each test topic:

- Sends topic to purple agent via A2A protocol
- Purple agent returns sentiment analysis
- Measures response time
- Tracks all results

### 3. Ground Truth Scoring

- Compares predicted sentiment to verified ground truth
- Scoring system:
  - **1.0**: Exact match (e.g., positive = positive)
  - **0.6**: Close match (e.g., mixed ≈ neutral)
  - **0.4**: Partial credit (e.g., positive when answer is mixed)
  - **0.0**: Wrong (e.g., positive when answer is negative)

### 4. Aggregation

- Calculates overall accuracy
- Breaks down performance by category (technology, AI, entertainment, etc.)
- Breaks down performance by difficulty (easy, medium, hard)
- Tracks timing metrics

### 5. Report Generation

- Creates structured results for leaderboard
- Includes individual test results
- Provides summary statistics

## Test Suite

### Categories (26 topics total)

- **Technology**: iPhone 16, M4 MacBook Pro, Steam Deck, Windows 11
- **AI**: ChatGPT, GitHub Copilot, AI replacing jobs, AI generated art
- **Social Media**: Twitter rebrand to X, Threads app
- **Entertainment**: Taylor Swift Eras Tour, Barbie movie, Baldur's Gate 3
- **Workplace**: Remote work, 4-day work week, return to office mandates
- **Economy**: Inflation 2024, cryptocurrency regulation
- **Health**: Ozempic, mental health awareness
- **Edge Cases**: Pineapple on pizza, daylight saving time, self-checkout

### Difficulty Levels

- **Easy**: Clear sentiment (iPhone 16 → positive)
- **Medium**: Mixed opinions (Windows 11 → mixed)
- **Hard**: Controversial (pineapple on pizza → mixed)

## Ground Truth Verification

Each topic includes:

- Verified sentiment from multiple sources
- Confidence score (how certain we are)
- Verification method used
- Number of sources checked
- Date verified
- Key evidence and sentiment breakdown

Example:

```python
"iPhone 16": {
    "verified_sentiment": "positive",
    "confidence": 0.85,
    "sources_checked": 15,
    "sentiment_breakdown": {
        "positive": 0.70,
        "negative": 0.10,
        "neutral": 0.15,
        "mixed": 0.05
    }
}
```

## Evaluation Process

```
Assessment Request
        ↓
Load Test Suite (5-26 topics)
        ↓
For each topic:
  ├─→ Send to Purple Agent
  ├─→ Receive sentiment + confidence
  ├─→ Compare to ground truth
  ├─→ Calculate accuracy score
  └─→ Record timing
        ↓
Aggregate Results:
  ├─→ Overall accuracy
  ├─→ By category
  ├─→ By difficulty
  └─→ Individual results
        ↓
Format for AgentBeats leaderboard
        ↓
Return structured JSON
```

## Output Format

```json
{
  "pass_rate": 0.8,
  "time_used": 4.5,
  "max_score": 1.0,
  "details": {
    "summary": {
      "total_tests": 10,
      "correct": 8,
      "accuracy": 0.8,
      "average_score": 0.85,
      "total_time": 45.2
    },
    "by_category": {
      "technology": {
        "accuracy": 0.9,
        "average_score": 0.92,
        "total": 5
      }
    },
    "results": [
      {
        "topic": "iPhone 16",
        "expected": "positive",
        "actual": "positive",
        "correct": true,
        "score": 1.0,
        "confidence": 0.85,
        "time_taken": 3.2
      }
    ]
  }
}
```

## Leaderboard Metrics

### Overall Performance

- **Accuracy %**: Percentage of correct predictions
- **Avg Score**: Average ground truth score (0.0-1.0)
- **Avg Time**: Average seconds per topic
- **Tests**: Total topics evaluated

### By Category

- Shows performance breakdown by topic category
- Helps identify agent strengths/weaknesses

## Running Locally

```bash
# Install dependencies
uv sync

# Run server
uv run python server.py --host 127.0.0.1 --port 9009
```

## Docker

```bash
docker build --platform linux/amd64 -t green-sentiment:v1 .
docker run -p 9009:9009 green-sentiment:v1
```

## Testing

```bash
# Test green agent
uv run pytest test_agent.py --agent-url http://localhost:9009
```

## Configuration

Assessment can be configured via `config` in scenario.toml:

```toml
[config]
num_tasks = 10           # Number of topics to test (max 26)
test_suite = "standard"  # "quick" (5), "standard" (10), or "full" (26)
```

## Design Principles

### Why Ground Truth?

- **Objective evaluation**: Not opinion-based
- **Reproducible**: Same topics, same scoring
- **Fair comparison**: All agents tested equally
- **Quality control**: Verified against multiple sources

### Why These Topics?

- **Diverse domains**: Technology to food debates
- **Recent events**: Relevant to current sentiment
- **Varied difficulty**: Tests different capabilities
- **Well-documented**: Abundant online sources
- **Clear sentiment**: Ground truth verifiable

### Scoring Philosophy

- **Partial credit**: Recognizes nuance (mixed ≈ neutral)
- **Strict on opposites**: No credit for wrong polarity
- **Confidence-aware**: Ground truth includes uncertainty
- **Time-balanced**: Speed matters but accuracy more

## Quality Assurance

Each ground truth entry:

1. Researched from 10-30 sources
2. Verified within last 3 months
3. Includes sentiment distribution
4. Documents verification method
5. Provides key evidence quotes

## Architecture

```
AgentBeats Platform
        ↓
Assessment Request (JSON)
        ↓
Green Agent Server (A2A)
        ↓
Agent.run() receives request
        ↓
Load test_topics.py + ground_truth.py
        ↓
For each topic:
  A2A Client → Purple Agent
        ↓
Score with ground_truth.py
        ↓
Aggregate results
        ↓
Return structured data
        ↓
AgentBeats parses for leaderboard
```

## Files

- **agent.py**: Main evaluation logic
- **test_topics.py**: 26 test topics with metadata
- **ground_truth.py**: Verified sentiment data
- **server.py**: A2A server setup
- **executor.py**: Task execution handler
- **messenger.py**: A2A client for talking to purple agents

## Extensibility

To add new topics:

1. Add to `test_topics.py`:

```python
{
    "topic": "New Product",
    "expected_sentiment": "positive",
    "category": "technology",
    "difficulty": "easy"
}
```

2. Add ground truth to `ground_truth.py`:

```python
"New Product": {
    "verified_sentiment": "positive",
    "confidence": 0.80,
    "sources_checked": 15,
    # ... verification details
}
```

## Competition Use

This green agent is designed for the AgentBeats competition:

- Tests genuine sentiment analysis capabilities
- Requires web search and aggregation
- Evaluates accuracy against real-world data
- Fair, reproducible, automated assessment

---

Built for AgentBeats - advancing agent evaluation standards.
