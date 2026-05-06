# Technical Decisions & Justifications

## 1. Model Selection: Why `mistral`?

### Context
For a balanced YouTube video summarizer using Ollama, we need a model that:
- ✅ Runs efficiently on local hardware
- ✅ Understands context well (for long transcripts)
- ✅ Generates coherent summaries
- ✅ Reasonable inference speed
- ✅ Not too memory-hungry

### Candidates Analysis

| Model | Size | Speed | Quality | Memory | Best For |
|-------|------|-------|---------|--------|----------|
| **mistral** | 7B | ⭐⭐⭐⭐ Fast | ⭐⭐⭐⭐ Good | 4-5GB | 🎯 **CHOSEN** |
| llama2 | 7B | ⭐⭐⭐ Medium | ⭐⭐⭐ Good | 4GB | General purpose |
| neural-chat | 7B | ⭐⭐⭐ Medium | ⭐⭐⭐⭐ Great | 4GB | Chat-optimized |
| dolphin-mixtral | 47B | ⭐ Slow | ⭐⭐⭐⭐⭐ Excellent | 24GB | Overkill for summarization |
| orca-mini | 3B | ⭐⭐⭐⭐⭐ Very fast | ⭐⭐ Fair | 2GB | Too basic for complex summaries |

### Why Mistral?

**Technical Justification**:

1. **Inference Speed** ⚡
   - Mistral 7B is optimized for fast inference (~50-100 tokens/sec on modern CPU)
   - Keeps user waiting time reasonable (typically 10-20 seconds for a summary)
   - Better than llama2 in real-world performance

2. **Quality-to-Size Ratio** 📊
   - Mistral 7B outperforms Llama2 7B on summarization benchmarks
   - Better instruction following than older models
   - Proven track record for text understanding

3. **Memory Efficiency** 💾
   - 7B parameters ≈ 4-5GB VRAM needed
   - Runs comfortably on consumer hardware (8GB+ RAM systems)
   - Can offload to CPU if GPU limited

4. **Context Window** 📄
   - 32K context length (more than enough for YouTube transcripts)
   - Handles even long-form videos (2-3 hour videos generate ~50K tokens of transcript)

5. **Community Support** 🤝
   - Well-maintained in Ollama registry
   - Active community for troubleshooting
   - Good documentation

### Performance Estimates (Local Execution)

```
Task: Summarize 1-hour YouTube video (~80K characters transcript)

Timeline (on MacBook Pro M1/M2):
├─ Audio Download: 30-60 seconds
├─ Transcription (Whisper): 2-5 minutes
├─ Summarization (Mistral):
│  ├─ Short (100-150 words): 15-20 seconds
│  ├─ Medium (200-300 words): 20-30 seconds
│  └─ Detailed (400-500 words): 30-45 seconds
└─ Database Save: <1 second
─────────────────────────────────
Total: ~3-6 minutes (acceptable for user)
```

### Load Command
```bash
ollama pull mistral
ollama run mistral "Hello, test"
```

---

## 2. Stack Choices

### Transcription: OpenAI Whisper (Local)
**Why Local Whisper and NOT Deepgram?**
- ✅ Runs 100% offline (privacy + no API costs)
- ✅ Free
- ✅ Lightweight (base model ~140MB)
- ✅ Accuracy comparable to commercial services
- ✅ No rate limiting

**Trade-off**: Slower than Deepgram API (~2-3x slower), but acceptable for local use case

### Database: SQLite
**Why NOT MongoDB/PostgreSQL?**
- ✅ Zero setup required
- ✅ File-based (auto-portable)
- ✅ Sufficient for local app
- ✅ Easy backups (just copy the .db file)
- ❌ Limited to single process (fine for this app)

---

## 3. Dependency Choices

### requirements.txt (Not Poetry/UV)
**Justification**:
- ✅ User requested "light and easy"
- ✅ Simple, human-readable
- ✅ No lock file complexity
- ✅ Minimal overhead
- ✅ Works everywhere (every Python environment)

**Minimal Dependencies**:
```
streamlit         # UI framework
yt-dlp            # YouTube download
openai-whisper    # Transcription
requests          # HTTP calls to Ollama
```

---

## 4. Summary Length Strategy

### Three-Tier Approach

```
Length Type    | Word Count | Use Case              | Generation Time |
─────────────────────────────────────────────────────────────────────
short          | 100-150    | Quick overview        | 15-20s         |
medium         | 200-300    | Balanced info         | 20-30s         |
detailed       | 400-500    | Comprehensive notes   | 30-45s         |
```

**Implementation**:
- User selects via dropdown
- Prompt template adjusts accordingly
- Stored in DB for reference

---

## 5. Error Handling Philosophy

### Principle: "Fail Gracefully"
1. **Validation First**: Check before executing
2. **Informative Messages**: Tell user what went wrong
3. **Retry Logic**: For transient errors (network)
4. **Logging**: All errors logged for debugging

### Common Errors We Handle

1. **Invalid URL** → Clear message, retry input
2. **Ollama Offline** → Prompt user to start Ollama
3. **Network Timeout** → Offer retry button
4. **Large Video** → Warn about processing time
5. **Corrupted Audio** → Check file integrity

---

## 6. Performance Optimization Strategies

### Phase 1 (MVP)
- Single URL processing
- No caching
- Sequential operations

### Phase 2 (Future)
- Transcript caching for same video
- Async processing (threaded)
- Ollama response caching with same prompt

### Phase 3 (Advanced)
- Batch processing
- GPU acceleration detection
- CDN for model weights (if cloud deployed)

---

## 7. Storage Architecture

### Why Store Summaries?

1. **User History**: See previous summaries
2. **Reprocessing**: Generate different length summaries from same transcript
3. **Analytics**: (Future) Track popular videos, summaries

### Database Schema Rationale

```sql
CREATE TABLE summaries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  url TEXT UNIQUE NOT NULL,           -- Prevent duplicate processing
  title TEXT,                          -- Video title (nice display)
  transcript TEXT NOT NULL,            -- Full transcript (for reprocessing)
  summary TEXT NOT NULL,               -- Generated summary
  length_type TEXT NOT NULL,           -- For filtering/regenerating
  created_at TIMESTAMP DEFAULT NOW()   -- Track when created
);
```

**Indexes**:
- `url`: Unique constraint (fast lookup)
- `created_at`: For sorting by date

---

## 8. API Integration: Ollama

### Why Local Ollama Instead of OpenAI API?

| Factor | OpenAI API | Local Ollama |
|--------|-----------|-------------|
| Cost | $$$ per request | $0 (local) |
| Privacy | Data sent to servers | 100% local |
| Latency | 1-3s | 15-30s |
| Reliability | Depends on internet | Works offline |
| Rate limits | Yes | No |
| **Best For** | Production services | Local development |

**Our Choice**: Local Ollama (user has it installed, privacy + cost)

### API Endpoint
```
http://localhost:11434/api/generate
Method: POST
Timeout: 60 seconds (Mistral needs time to think)
```

---

## 9. Logging Strategy

### Why Structured Logging?

```python
# Good
logger.info("Summary generated", extra={
    "url": url,
    "transcript_length": len(transcript),
    "summary_length": len(summary),
    "model": "mistral",
    "duration_seconds": elapsed
})

# Bad
print(f"Done! {url}")
```

### Log Levels
- `DEBUG`: Function entry/exit
- `INFO`: Major steps (download, transcribe, summarize)
- `WARNING`: Retries, long durations
- `ERROR`: Failures, invalid inputs

---

## 10. Future Considerations

### Scalability Path
```
Local App (Current)
        ↓
FastAPI backend + SQLite
        ↓
Multi-user with PostgreSQL
        ↓
Distributed with Celery + Redis
        ↓
Cloud LLM service (if needed)
```

For now: Focus on clean, modular code → easy to migrate

---

## Summary: Design Decisions Table

| Decision | Choice | Why |
|----------|--------|-----|
| LLM Model | Mistral 7B | Speed + quality balance |
| UI | Streamlit | Quick, effective, easy |
| Transcription | Whisper Local | Offline, free, private |
| Database | SQLite | Zero setup, portable |
| Dependencies | requirements.txt | Light, simple |
| Audio Source | yt-dlp | Reliable, maintained |
| API Client | requests | Minimal, standard |
| Error Handling | Try-catch + logging | User-friendly + debuggable |

---

## Next Steps for Learning

This architecture teaches:
1. **Separation of Concerns**: Each module has ONE job
2. **Error Handling**: Real-world considerations
3. **Data Persistence**: How to store and retrieve
4. **API Integration**: Calling external services
5. **UI Development**: Creating user-friendly interfaces
6. **System Design**: Thinking like an architect

Great interview prep! 🎯
