from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from geopy.distance import geodesic


def calculate_location_similarity(lat1, lon1, lat2, lon2):

    if None in (lat1, lon1, lat2, lon2):
        return 0

    distance = geodesic(
        (lat1, lon1),
        (lat2, lon2)
    ).meters

    if distance <= 50:
        return 100
    elif distance <= 100:
        return 75
    elif distance <= 200:
        return 50
    else:
        return 0


def calculate_text_similarity(description1, description2):

    if not description1 or not description2:
        return 0

    vectorizer = TfidfVectorizer()

    try:
        vectors = vectorizer.fit_transform([
            description1,
            description2
        ])

        similarity = cosine_similarity(
            vectors[0:1],
            vectors[1:2]
        )[0][0]

        return round(similarity * 100, 2)

    except ValueError:
        return 0


def detect_duplicate(new_complaint, existing_complaint):

    location_score = calculate_location_similarity(
        new_complaint.latitude,
        new_complaint.longitude,
        existing_complaint.latitude,
        existing_complaint.longitude
    )

    category_score = (
        100 if new_complaint.category.lower().strip()
        == existing_complaint.category.lower().strip()
        else 0
    )

    text_score = calculate_text_similarity(
        new_complaint.description,
        existing_complaint.description
    )

    final_score = (
        location_score * 0.35 +
        category_score * 0.25 +
        text_score * 0.40
    )

    return {
        "location_score": location_score,
        "category_score": category_score,
        "text_score": text_score,
        "duplicate_score": round(final_score, 2)
    }