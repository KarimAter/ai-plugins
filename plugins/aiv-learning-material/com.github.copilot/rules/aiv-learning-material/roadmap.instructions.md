---
applyTo: '**/docs/**/*.md'
description: 'AIV learning roadmap used to classify a topic into a Track, Concept and roadmap item, and to resolve the repository path and canonical filename for its learning-material document.'
---

# AIV Roadmap — Track and Path Classification

This file is the source of truth for roadmap classification and repository paths. Do not restate, summarize or duplicate this content anywhere else — the skill and agent both read it directly.

Every Track, Concept and item is numbered `<track>.<concept>.<item>` (e.g. Streaming is `1.1.10` — Track 1, Concept 1, item 10). Use these numbers, together with the item name, when classifying a topic.

`<PROJECT_ROOT>` means `<YOUR_WORK_FOLDER> Projects/aiv-learning` everywhere it appears below. Every domain `Path:` is written as an absolute path rooted there, not a relative `docs/...` path — a relative path resolves against whatever folder the current session's working directory happens to be, which is not reliably this project. If the project ever moves, update this one line instead of every path below.

Track 1 holds the foundation-level concept for every domain, one per Concept: 1.1 LLM & GenAI, 1.2 RAG, 1.3 Agentic AI, 1.4 Machine Learning, 1.5 Production AI. Tracks 2–5 each hold exactly one Concept, numbered `x.1`: that domain's specialization content, building on its Track 1 foundation. A domain's foundation and specialization concepts share that domain's single repository path (see Path rule below).

The resolved `<track>.<concept>.<item>` number must be written into the document's frontmatter (`item`, plus the numbered `track` and `concept` fields — see the metadata schema in [content-template.instructions.md](./content-template.instructions.md)). This closes the loop between the roadmap and the artifact: the document is traceable back to its roadmap entry without a manual lookup.

## Track 1 — Foundations

### 1.1 LLM & GenAI Fundamentals

Path: `<PROJECT_ROOT>/docs/llm-genai/`

1. LLM Fundamentals
2. Transformer Architecture
3. Tokens
4. Context
5. LLM APIs
6. Prompt Engineering
7. Context Engineering
8. Structured Outputs
9. Tool / Function Calling
10. Streaming
11. State & Sessions
12. Model Selection
13. Model Configuration
14. Reasoning Models
15. Multimodal AI

### 1.2 RAG Fundamentals

Path: `<PROJECT_ROOT>/docs/rag/`

1. RAG Architecture
2. Embeddings
3. Chunking
4. Vector Databases
5. Similarity Search
6. Hybrid Search
7. Reranking
8. RAG Evaluation
9. Knowledge Ingestion
10. Knowledge Freshness

### 1.3 Agentic AI Fundamentals

Path: `<PROJECT_ROOT>/docs/agentic-ai/`

1. Agents vs Workflows
2. Agent Architecture
3. Planning
4. Tool Calling
5. Memory
6. State
7. Sessions
8. MCP
9. Human-in-the-Loop
10. Agent Evaluation
11. Agent Security

### 1.4 Machine Learning Fundamentals

Path: `<PROJECT_ROOT>/docs/machine-learning/`

1. ML Fundamentals
2. Supervised Learning
3. Unsupervised Learning
4. Classification
5. Regression
6. Clustering
7. Anomaly Detection
8. Time-Series Forecasting
9. Feature Engineering
10. Model Selection
11. Model Evaluation
12. MLOps

### 1.5 Production AI Fundamentals

Path: `<PROJECT_ROOT>/docs/production-ai/`

1. Model Serving
2. Cloud vs Local LLMs
3. AI Gateway
4. Provider Abstraction
5. Model Routing
6. Scaling
7. Latency
8. Caching
9. AI Observability
10. AI Security
11. AI Reliability
12. LLMOps / MLOps

## Track 2 — RAG (specialization)

### 2.1 RAG & Knowledge AI

Path: `<PROJECT_ROOT>/docs/rag/`

1. Document Processing
2. Parsing & Extraction
3. Advanced Chunking
4. Metadata Design
5. Ingestion Pipelines
6. Incremental Ingestion
7. Knowledge Versioning
8. Knowledge Freshness
9. Embedding Models
10. Vector Databases
11. Similarity Search
12. Keyword Search
13. Hybrid Search
14. Metadata Filtering
15. Top-K Optimization
16. Reranking
17. Query Transformation
18. Query Decomposition
19. Contextual Retrieval
20. Graph RAG
21. Multimodal RAG
22. Advanced RAG Architectures
23. Retrieval Evaluation
24. Precision & Recall
25. Ranking Metrics
26. Answer Evaluation
27. RAG Benchmarks
28. RAG Experiments

## Track 3 — Agentic AI (specialization)

### 3.1 Agentic AI

Path: `<PROJECT_ROOT>/docs/agentic-ai/`

1. Agent vs Workflow Design
2. Agent Loops
3. Planning Strategies
4. Decision Making
5. Agent Architecture Patterns
6. State Management
7. Session Management
8. Short-Term Memory
9. Long-Term Memory
10. Context Management
11. Tool Design
12. Tool Calling
13. API Integration
14. Action Validation
15. Human Approval
16. Agent Permissions
17. Agent Orchestration
18. Multi-Agent Systems
19. Agent Delegation
20. MCP
21. Failure Recovery
22. Autonomous Execution
23. Task Evaluation
24. Trajectory Evaluation
25. Tool-Use Evaluation
26. Agent Guardrails
27. Agent Security

## Track 4 — Machine Learning (specialization)

### 4.1 Machine Learning

Path: `<PROJECT_ROOT>/docs/machine-learning/`

1. Training & Validation
2. Features & Labels
3. Overfitting & Underfitting
4. Data Preparation
5. Data Quality
6. Classification
7. Regression
8. Clustering
9. Anomaly Detection
10. Time-Series Forecasting
11. Recommendation Systems
12. Deep Learning
13. Feature Engineering
14. Feature Selection
15. Feature Transformation
16. Data Leakage Prevention
17. Imbalanced Data
18. Model Selection
19. Hyperparameter Tuning
20. Cross-Validation
21. Model Metrics
22. Error Analysis
23. Explainability
24. Model Deployment
25. Model Monitoring
26. Model Drift
27. Model Versioning
28. ML Pipelines
29. MLOps

## Track 5 — Production AI (specialization)

### 5.1 Production AI & Infrastructure

Path: `<PROJECT_ROOT>/docs/production-ai/`

1. Model Serving
2. Cloud LLM Infrastructure
3. Local LLM Infrastructure
4. vLLM
5. GPU Infrastructure
6. Quantization
7. Inference Optimization
8. AI Gateway
9. Provider Abstraction
10. Model Registry
11. Model Routing
12. AI Services
13. Integration Architecture
14. Latency Optimization
15. Throughput Optimization
16. Scaling Strategies
17. Caching
18. Batching
19. Load Management
20. AI Tracing
21. LLM Observability
22. Agent Observability
23. RAG Observability
24. Cost Observability
25. Quality Monitoring
26. Logging & Alerting
27. AI Telemetry Standards
28. AI Security
29. Prompt Injection Protection
30. Data Protection
31. Access Control
32. Guardrails
33. Reliability Engineering
34. Fallback Strategies
35. Disaster Recovery
36. AI CI/CD
37. Model Versioning
38. Evaluation Pipelines
39. Experiment Tracking
40. Production Monitoring
41. AI Lifecycle Management

## Path rule

Each domain has exactly one repository path, shared by its Track 1 foundation concept and its Track 2–5 specialization concept. If an item appears with the same name in both, keep one canonical Markdown document at that domain's path.

Use `<item>.<kebab-case-name>.md` as the filename, where `<item>` is the full `<track>.<concept>.<item>` number.

Example: item `1.2.7` "Reranking" is `<PROJECT_ROOT>/docs/rag/1.2.7.reranking.md`. Its domain also has a Track 2–5 item of the same name, `2.1.16` "Reranking" — per the rule above, that's the same canonical document, not a second file. When a document is shared this way, the **foundation (Track 1) item number** is the one used in the filename; it doesn't get renamed to the specialization number when specialist depth is added to it later.

## Overlapping item names across tracks

A few item names exist in more than one domain (different Track, different path). Do not guess — use the heuristic below, and only ask the user if it still doesn't resolve:

- **Model Selection** (`1.1.12`, `1.4.10`, `4.1.18`) — Track 1's `1.1` (`<PROJECT_ROOT>/docs/llm-genai/`) when the topic is choosing/configuring which LLM/API to call; Track 1's `1.4` or Track 4 (`<PROJECT_ROOT>/docs/machine-learning/`) when the topic is choosing a classical ML/statistical model or algorithm.
- **Tool / Function Calling** (`1.1.9`) vs **Tool Calling** (`1.3.4`/`3.1.12`) — Track 1's `1.1` for a single request/response tool-call turn; Track 1's `1.3` or Track 3 (`<PROJECT_ROOT>/docs/agentic-ai/`) when the topic is an agent invoking tools across a multi-step loop.
- **State & Sessions** (`1.1.11`) vs **Sessions** (`1.3.7`) / **Session Management** (`3.1.7`) — Track 1's `1.1` for per-request conversation state in an LLM API; Track 1's `1.3` or Track 3 for persistent agent session/memory management across a longer-running task.
- **Memory** (`1.3.5`) vs **Short-Term Memory** (`3.1.8`) / **Long-Term Memory** (`3.1.9`) — `1.3` foundation covers what agent memory is generally; Track 3 specialization splits it into short-term (working/session-scoped) and long-term (persisted across sessions).
- **State** (`1.3.6`) vs **State & Sessions** (`1.1.11`) / **State Management** (`3.1.6`) — Track 1's `1.1` for per-request LLM API conversation state; Track 1's `1.3` for an agent's current task/execution state; Track 3 for the deeper implementation of managing that state.
- **MLOps** (`1.4.12`/`4.1.29`) vs **LLMOps / MLOps** (`1.5.12`) — Track 1's `1.4` or Track 4 for classical ML training/deployment pipelines; Track 1's `1.5` (`<PROJECT_ROOT>/docs/production-ai/`) for LLM-serving and AI-infrastructure operations.

These are the only known collisions as of this roadmap version. If a new item is added that collides with an existing name in a different domain, add it here rather than leaving the ambiguity implicit.
