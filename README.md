# GDS Tariff & Refund Calculation RAG Engine

A portfolio implementation that parses synthetic Category 16-style tariff records, retrieves candidate rules, and calculates quotes with deterministic integer arithmetic. The parser accepts the pipe-delimited fixture format in `tariffs.txt`. The fixtures use illustrative carriers and entirely fictional fare terms.

## Desktop walkthrough

These recordings show the local applications running with fictional data. Each screenshot pair shows the workspace before and after an action.

### Fare refund worksheet

[![Screenshot of Fare refund worksheet](media/refund-result.png)](media/refund-result.png)

[Watch the narrated MP4](https://raw.githubusercontent.com/dinusugathan/GDS-Tariff-Refund-Calculation-RAG-Engine/main/media/refund.mp4) · [Starting screen](media/refund-start.png) · [Result screen](media/refund-result.png)

To run the desktop interface, install PyQt5 in your Python environment and launch it from this directory. Each window starts with a fresh sample session.

```sh
python -m pip install PyQt5
python desktop.py
```

## Run locally

Python 3.10 or newer. Default retrieval combines BM25 with token cosine similarity. Exact carrier, market, and event matching are required for a quote, independent of search rank.

```bash
python app.py search "emirates gulf date change"
python app.py quote 6E DOMESTIC CANCEL 8000 24
python app.py quote AI DOMESTIC CANCEL 8000 1 --medical
python -m unittest -v
```

A cancellation subtracts the airline penalty and agency fee, flooring the refund at zero. A change quote reports fees before fare difference. The medical flag represents verified eligibility evidence supplied by an upstream operator. The rules determine whether it can waive a penalty.

## Optional dense retrieval and reranking

```bash
python -m pip install -r requirements-semantic.txt
python app.py search --semantic "emirates gulf date change"
```

This mode combines BM25 with MiniLM embedding similarity, then reranks the top five with FlashRank TinyBERT. The models download on first use. Search returns rule evidence and the calculator produces the answer without an LLM.

This project has no live GDS connection or licensed ATPCO data. Use the carrier's confirmed fare rule and settlement process for real tickets.
