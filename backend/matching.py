"""
Alias Table and Fuzzy Item Matching for DukaanSaathi Kiryana Shop.
Maps common Urdu (script), Roman Urdu, and English names/misspellings to canonical item IDs.
"""

import re
import difflib
from typing import List, Dict, Optional, Tuple, NamedTuple

class MatchingCandidate(NamedTuple):
    item_id: str
    canonical_name: str
    score: float
    matched_alias: str

# Pre-defined Kiryana Item Definitions & Aliases
ITEM_CATALOG = {
    "item_cheeni": {
        "id": "item_cheeni",
        "canonical_name": "Cheeni",
        "urdu_name": "چینی",
        "default_unit": "kg",
        "aliases": [
            "cheeni", "chini", "sugar", "shakar", "chiny", "cheeny",
            "چینی", "شکر", "چينی"
        ]
    },
    "item_atta": {
        "id": "item_atta",
        "canonical_name": "Atta",
        "urdu_name": "آٹا",
        "default_unit": "kg",
        "aliases": [
            "atta", "aata", "flour", "gandum", "chakki atta", "wheat flour",
            "آٹا", "اٹا", "گندم"
        ]
    },
    "item_chai_patti": {
        "id": "item_chai_patti",
        "canonical_name": "Chai Patti",
        "urdu_name": "چائے پتی",
        "default_unit": "kg",
        "aliases": [
            "chai", "chai patti", "chaepatti", "patti", "tea", "lipton", "tapal",
            "چائے", "چائے پتی", "پتی"
        ]
    },
    "item_ghee": {
        "id": "item_ghee",
        "canonical_name": "Banaspati Ghee",
        "urdu_name": "بناسپتی گھی",
        "default_unit": "kg",
        "aliases": [
            "ghee", "banaspati", "dalda ghee", "ghee banaspati", "banaspati ghee",
            "گھی", "بناسپتی گھی", "ڈالڈا"
        ]
    },
    "item_daal_chana": {
        "id": "item_daal_chana",
        "canonical_name": "Daal Chana",
        "urdu_name": "دال چنا",
        "default_unit": "kg",
        "aliases": [
            "daal chana", "chana daal", "chana", "chane ki daal", "chana dal",
            "دال چنا", "چنا دال"
        ]
    },
    "item_daal_moong": {
        "id": "item_daal_moong",
        "canonical_name": "Daal Moong",
        "urdu_name": "دال مونگ",
        "default_unit": "kg",
        "aliases": [
            "daal moong", "moong daal", "moong", "mong", "moong dal",
            "دال مونگ", "مونگ دال"
        ]
    },
    "item_basmati_rice": {
        "id": "item_basmati_rice",
        "canonical_name": "Basmati Chawal",
        "urdu_name": "باسمتی چاول",
        "default_unit": "kg",
        "aliases": [
            "chawal", "rice", "basmati", "basmati chawal", "kainat",
            "چاول", "باسمتی", "باسمتی چاول"
        ]
    },
    "item_cooking_oil": {
        "id": "item_cooking_oil",
        "canonical_name": "Cooking Oil",
        "urdu_name": "کوکنگ آئل",
        "default_unit": "liter",
        "aliases": [
            "cooking oil", "oil", "tail", "tel", "dalda oil", "mehran oil",
            "کوکنگ آئل", "تیل", "آئل"
        ]
    },
    "item_namak": {
        "id": "item_namak",
        "canonical_name": "Namak",
        "urdu_name": "نمک",
        "default_unit": "packet",
        "aliases": [
            "namak", "salt", "iodized salt", "national namak",
            "نمک"
        ]
    },
    "item_surkh_mirch": {
        "id": "item_surkh_mirch",
        "canonical_name": "Surkh Mirch",
        "urdu_name": "سرخ مرچ",
        "default_unit": "kg",
        "aliases": [
            "mirch", "surkh mirch", "lal mirch", "red chili", "chili powder", "laal mirch",
            "سرخ مرچ", "لال مرچ", "مرچ"
        ]
    }
}

def normalize_text(text: str) -> str:
    """Normalize text by lowercasing, removing punctuation and trimming."""
    if not text:
        return ""
    text = text.lower().strip()
    # Remove punctuation except spaces
    text = re.sub(r'[^\w\s\u0600-\u06FF]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def resolve_item(query: str, similarity_threshold: float = 0.65) -> Dict:
    """
    Resolve item by query using:
    1. Exact alias match
    2. Substring containment match
    3. Fuzzy string matching (Levenshtein/difflib ratio)
    
    Returns:
    {
        "status": "matched" | "ambiguous" | "not_found",
        "item_id": Optional[str],
        "canonical_name": Optional[str],
        "urdu_name": Optional[str],
        "candidates": List[str],
        "message": Optional[str]
    }
    """
    cleaned = normalize_text(query)
    if not cleaned:
        return {"status": "not_found", "item_id": None, "canonical_name": None, "candidates": []}

    # 1. Exact alias match
    for item_id, item_info in ITEM_CATALOG.items():
        for alias in item_info["aliases"]:
            if cleaned == normalize_text(alias):
                return {
                    "status": "matched",
                    "item_id": item_id,
                    "canonical_name": item_info["canonical_name"],
                    "urdu_name": item_info["urdu_name"],
                    "default_unit": item_info["default_unit"],
                    "confidence": 1.0,
                    "candidates": [item_info["canonical_name"]]
                }

    # 2. Substring & word boundary match
    # e.g. "daal" might match both "Daal Chana" and "Daal Moong" -> ambiguous
    substring_matches = []
    for item_id, item_info in ITEM_CATALOG.items():
        matched = False
        for alias in item_info["aliases"]:
            alias_norm = normalize_text(alias)
            # Check if cleaned is part of alias or alias is part of cleaned
            if cleaned == alias_norm or (len(cleaned) >= 3 and cleaned in alias_norm):
                substring_matches.append(MatchingCandidate(
                    item_id=item_id,
                    canonical_name=item_info["canonical_name"],
                    score=0.9,
                    matched_alias=alias
                ))
                matched = True
                break
            elif len(alias_norm) >= 3 and alias_norm in cleaned:
                substring_matches.append(MatchingCandidate(
                    item_id=item_id,
                    canonical_name=item_info["canonical_name"],
                    score=0.85,
                    matched_alias=alias
                ))
                matched = True
                break

    if len(substring_matches) == 1:
        match = substring_matches[0]
        item_info = ITEM_CATALOG[match.item_id]
        return {
            "status": "matched",
            "item_id": match.item_id,
            "canonical_name": item_info["canonical_name"],
            "urdu_name": item_info["urdu_name"],
            "default_unit": item_info["default_unit"],
            "confidence": match.score,
            "candidates": [item_info["canonical_name"]]
        }
    elif len(substring_matches) > 1:
        # Check if one match is strictly an exact token match
        exact_tokens = [m for m in substring_matches if normalize_text(m.matched_alias) == cleaned]
        if len(exact_tokens) == 1:
            match = exact_tokens[0]
            item_info = ITEM_CATALOG[match.item_id]
            return {
                "status": "matched",
                "item_id": match.item_id,
                "canonical_name": item_info["canonical_name"],
                "urdu_name": item_info["urdu_name"],
                "default_unit": item_info["default_unit"],
                "confidence": 1.0,
                "candidates": [item_info["canonical_name"]]
            }
        # Ambiguous! Spec Rule: "Ambiguous item or customer name: ask which one. Do not pick."
        candidate_names = list({m.canonical_name for m in substring_matches})
        return {
            "status": "ambiguous",
            "item_id": None,
            "canonical_name": None,
            "candidates": candidate_names,
            "message": f"Koun si item: {', '.join(candidate_names)}?"
        }

    # 3. Fuzzy string matching
    best_candidates: List[MatchingCandidate] = []
    for item_id, item_info in ITEM_CATALOG.items():
        highest_score = 0.0
        best_alias = ""
        for alias in item_info["aliases"]:
            score = difflib.SequenceMatcher(None, cleaned, normalize_text(alias)).ratio()
            if score > highest_score:
                highest_score = score
                best_alias = alias
        
        if highest_score >= similarity_threshold:
            best_candidates.append(MatchingCandidate(
                item_id=item_id,
                canonical_name=item_info["canonical_name"],
                score=highest_score,
                matched_alias=best_alias
            ))

    if not best_candidates:
        return {
            "status": "not_found",
            "item_id": None,
            "canonical_name": None,
            "candidates": []
        }

    # Sort by score descending
    best_candidates.sort(key=lambda x: x.score, reverse=True)

    # Check for ambiguity: if top 2 scores are very close (within 0.08)
    if len(best_candidates) > 1 and (best_candidates[0].score - best_candidates[1].score) < 0.08:
        candidate_names = [b.canonical_name for b in best_candidates[:3]]
        return {
            "status": "ambiguous",
            "item_id": None,
            "canonical_name": None,
            "candidates": candidate_names,
            "message": f"Aap ka matlab {', ya '.join(candidate_names)} mein se koun sa hai?"
        }

    top_match = best_candidates[0]
    item_info = ITEM_CATALOG[top_match.item_id]
    return {
        "status": "matched",
        "item_id": top_match.item_id,
        "canonical_name": item_info["canonical_name"],
        "urdu_name": item_info["urdu_name"],
        "default_unit": item_info["default_unit"],
        "confidence": round(top_match.score, 2),
        "candidates": [item_info["canonical_name"]]
    }
