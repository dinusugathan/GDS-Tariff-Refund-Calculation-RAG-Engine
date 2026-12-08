"""Retrieve synthetic airline tariff records and calculate a quote."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import json
from math import log1p, sqrt
from pathlib import Path
import re


@dataclass(frozen=True)
class Rule:
    carrier: str
    market: str
    action: str
    cutoff: int
    penalty: int
    fee: int
    late_surcharge: int
    waiver: bool
    text: str


def parse_rules(path):
    rules = []
    keys = set()
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        carrier, market, action, cutoff, penalty, fee, late, waiver, text = line.split("|")
        key = (carrier, market, action)
        amounts = tuple(map(int, (cutoff, penalty, fee, late)))
        if (key in keys or action not in ("CANCEL", "CHANGE")
                or waiver not in ("YES", "NO") or min(amounts) < 0 or not text.strip()):
            raise ValueError(f"Invalid or duplicate tariff {key}")
        keys.add(key)
        rules.append(Rule(*key, *amounts, waiver == "YES", text))
    return rules


def words(text):
    return re.findall(r"\w+", text.casefold())


def rank(rules, query, semantic=False):
    if not rules:
        return []
    tokens = words(query)
    documents = [Counter(words(rule.text)) for rule in rules]
    lengths = [sum(doc.values()) for doc in documents]
    average = sum(lengths) / len(rules)
    dense_scores = []
    if semantic:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        vectors = model.encode([query] + [rule.text for rule in rules], normalize_embeddings=True)
        dense_scores = (vectors[1:] @ vectors[0]).tolist()
    query_counts = Counter(tokens)
    scores = []
    for index, doc in enumerate(documents):
        bm25 = 0.0
        for term in query_counts:
            frequency = doc[term]
            document_frequency = sum(term in item for item in documents)
            inverse_frequency = log1p((len(rules) - document_frequency + 0.5)
                                      / (document_frequency + 0.5))
            bm25 += inverse_frequency * 2.5 * frequency / (
                frequency + 1.5 * (0.25 + 0.75 * lengths[index] / average))
        norm = sqrt(sum(value ** 2 for value in doc.values())
                    * sum(value ** 2 for value in query_counts.values()))
        cosine = sum(query_counts[term] * doc[term] for term in query_counts) / norm if norm else 0
        similarity = dense_scores[index] if semantic else cosine
        scores.append((index, bm25 + similarity))
    ranked = sorted(scores, key=lambda item: item[1], reverse=True)
    if semantic:
        from flashrank import Ranker, RerankRequest

        reranker = Ranker(model_name="ms-marco-TinyBERT-L-2-v2")
        passages = [{"id": index, "text": rules[index].text} for index, _ in ranked[:5]]
        reranked = reranker.rerank(RerankRequest(query=query, passages=passages))
        return [rules[item["id"]] for item in reranked]
    return [rules[index] for index, score in ranked if score > 0]


def quote(rules, carrier, market, action, gross, hours, medical=False):
    if type(gross) is not int or gross <= 0 or type(hours) is not int or hours < 0:
        raise ValueError("Gross fare must be positive and hours must be non-negative")
    eligible = [rule for rule in rules if (rule.carrier, rule.market, rule.action)
                == (carrier.upper(), market.upper(), action.upper())]
    if len(eligible) != 1:
        raise ValueError("Exactly one matching carrier, market and action is required")
    rule = eligible[0]
    waived = rule.waiver and medical
    penalty = 0 if waived else rule.penalty + (rule.late_surcharge if hours < rule.cutoff else 0)
    result = {"currency": "INR", "rule": asdict(rule), "airline_penalty": penalty,
              "agency_fee": rule.fee, "medical_waiver": waived}
    if rule.action == "CANCEL":
        result["refund"] = max(0, gross - penalty - rule.fee)
    else:
        result["change_fee_before_fare_difference"] = penalty + rule.fee
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    search = actions.add_parser("search")
    search.add_argument("query")
    search.add_argument("--semantic", action="store_true")
    cost = actions.add_parser("quote")
    for name in ("carrier", "market", "event"):
        cost.add_argument(name)
    cost.add_argument("gross", type=int)
    cost.add_argument("hours", type=int)
    cost.add_argument("--medical", action="store_true")
    args = parser.parse_args()
    rules = parse_rules(Path(__file__).with_name("tariffs.txt"))
    try:
        if args.action == "search":
            result = [asdict(rule) for rule in rank(rules, args.query, args.semantic)]
        else:
            result = quote(rules, args.carrier, args.market, args.event,
                           args.gross, args.hours, args.medical)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
