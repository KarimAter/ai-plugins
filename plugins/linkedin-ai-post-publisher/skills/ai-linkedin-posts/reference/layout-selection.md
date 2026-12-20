# Layout selection

Six layouts. Step 3 of the workflow picks the mix for each of the four designs and
renders the result — layouts are never offered as a question. Use only the ones the
story can fill from its own text; when fewer than four are viable, let layouts repeat
across designs and say which designs share one.

## 1 — Pipeline / Flow

**Concept shape:** sequential, has ordered stages, something moves through it.
**Diagram:** left-to-right schematic with boxes and arrows; shapes carry meaning (cylinder = store, gradient block = model).
**Fits:** RAG architecture, ingestion and indexing, agent execution loop, MLOps lifecycle, CI/CD for AI, request routing, fine-tuning workflow, evaluation pipeline.
**Avoid when:** the concept has no order — you'll invent a sequence that misleads.

## 2 — This vs That

**Concept shape:** a choice between two approaches, or two things routinely confused.
**Diagram:** one mini schematic per column; the shapes should differ structurally (straight chain vs loop).
**Fits:** agents vs workflows, RAG vs fine-tuning, cloud vs local LLMs, semantic vs hybrid search, supervised vs unsupervised, sync vs async inference, open vs closed models.
**Avoid when:** one side is obviously correct — the layout implies a real trade-off.

## 3 — Analogy Map

**Concept shape:** abstract, hard to picture, needs a mental model before the mechanism lands.
**Diagram:** a spatial metaphor drawn literally — a map, a space, a field of points.
**Fits:** embeddings, vector space, similarity search, semantic distance, model drift, temperature and sampling, latent space, clustering.
**Avoid when:** the analogy would create a wrong mental model that's hard to undo later. Always reconcile analogy with reality in `catch`.

## 4 — Real Artifact

**Concept shape:** best understood by seeing the actual input or output.
**Diagram:** none — two stacked code/data blocks, the "before" and the "after".
**Fits:** structured outputs, prompt engineering, tool/function calling, JSON schemas, system prompts, few-shot examples, chunking strategies, eval rubrics.
**Avoid when:** you'd have to invent an artifact that isn't realistic.

## 5 — Anatomy / Breakdown

**Concept shape:** a system made of distinct named parts.
**Diagram:** central element with labelled components around it, dotted leader lines, numbered.
**Fits:** agent architecture, RAG components, AI gateway, observability stack, transformer blocks, guardrail layers, LLM application stack.
**Avoid when:** there are more than about five parts — it gets cluttered.

## 6 — Myth vs Reality

**Concept shape:** widely misunderstood; a popular belief is wrong or oversimplified.
**Diagram:** whatever proves the point — a curve, a comparison, a distribution.
**Fits:** context windows, "bigger model = better", "AI replaces engineers", fine-tuning vs RAG confusion, hallucination causes, token costs, prompt-length assumptions.
**Avoid when:** the "myth" is a strawman nobody actually believes.

---

## Multi-fit concepts

Many concepts fit several layouts, and the choice changes the post. That is exactly what separates the four designs, e.g.:

> **Chunking** — _Artifact_ shows real text being split, _Pipeline_ shows where chunking sits in ingestion, _Myth_ corrects "bigger chunks are better", _Analogy_ pictures overlap as a sliding window.

Rank by which teaches fastest, and lead the strongest design with it.
