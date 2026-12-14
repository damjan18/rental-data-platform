select review_id, overall_score, cleanliness_score, location_score, value_score
from {{ ref('stg_reviews') }}
where overall_score not between 1 and 10
    or cleanliness_score not between 1 and 10
    or location_score not between 1 and 10
    or value_score not between 1 and 10