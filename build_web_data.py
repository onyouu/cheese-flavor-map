"""
웹 페이지(index.html)가 읽는 경량 데이터 파일 두 개를 만듭니다.

- web_map.json     : 지도를 그리는 데 필요한 최소 정보 (먼저 로드 → 빠른 첫 화면)
- web_details.json : 상세 카드용 정보 (백그라운드 로드)

- 지도 좌표 (umap_coordinates.json)
- 검색량 (all_cheeses_with_search.json)
- 설명 / URL / 맛 태그 (cheese_dataset_v2.json)
- 요약 속성 (cheese_summary_crawled.json)
- 비슷한 치즈: 2D 좌표가 아니라 원본 임베딩(embeddings_v2.npy) 코사인 유사도 기준 상위 N개

파이프라인 데이터가 바뀌면 다시 실행하세요:  python build_web_data.py
"""
import json
import numpy as np

TOP_K = 6
MAP_OUTPUT = "web_map.json"
DETAIL_OUTPUT = "web_details.json"
GROUP_KEYS = ["summary_milk", "summary_country", "summary_moisture_and_type", "summary_texture"]

TASTE_KEYS = ["dairy", "earthy_animal", "fruity_floral", "nutty_roasted",
              "spicy_herbaceous", "texture", "infusions"]


def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    coords = load("umap_coordinates.json")
    search = {c["name"]: c.get("search_volume", 0) for c in load("all_cheeses_with_search.json")}
    v2 = load("cheese_dataset_v2.json")
    summary = load("cheese_summary_crawled.json")
    names = load("metadata_v2.json")
    emb = np.load("embeddings_v2.npy").astype(np.float32)

    # 코사인 유사도 기반 최근접 이웃
    emb /= np.linalg.norm(emb, axis=1, keepdims=True) + 1e-12
    sims = emb @ emb.T
    np.fill_diagonal(sims, -np.inf)
    nn_idx = np.argsort(-sims, axis=1)[:, :TOP_K]
    similar = {names[i]: [names[j] for j in nn_idx[i]] for i in range(len(names))}

    map_out, detail_out = [], {}
    for name, c in coords.items():
        d = v2.get(name, {})
        s = summary.get(name, {})
        taste = d.get("taste", {}) or {}
        map_out.append({
            "name": name,
            "x": round(c["x"], 3),
            "y": round(c["y"], 3),
            "sv": int(search.get(name) or 0),
            "g": {k: s[k] for k in GROUP_KEYS if s.get(k)},
        })
        detail_out[name] = {
            "url": d.get("url", ""),
            "desc": (d.get("raw_description") or "").strip(),
            "summary": s,
            "taste": {k: taste[k] for k in TASTE_KEYS if taste.get(k)},
            "similar": similar.get(name, []),
        }

    for path, data in ((MAP_OUTPUT, map_out), (DETAIL_OUTPUT, detail_out)):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        print(f"{path}: {len(data)} cheeses")


if __name__ == "__main__":
    main()
