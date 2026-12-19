from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def rank_creators(
    user_prompt,
    candidates,
    top_k=5
):

    if not candidates:
        return []

    documents = []

    for creator in candidates:

        niche = creator.get("niche") or ""
        bio = creator.get("bio") or ""

        document = f"{niche} {niche} {bio}"

        documents.append(document)

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2)
    )

    vectors = vectorizer.fit_transform(
        [user_prompt] + documents
    )

    similarities = cosine_similarity(
        vectors[0:1],
        vectors[1:]
    )[0]

    results = []

    for creator, similarity in zip(
        candidates,
        similarities
    ):

        result = creator.copy()

        result["similarity_score"] = round(
            float(similarity), 4
        )

        results.append(result)

    results.sort(
        key=lambda c: (
            c["similarity_score"],
            c["search_score"]
        ),
        reverse=True
    )

    return results[:top_k]