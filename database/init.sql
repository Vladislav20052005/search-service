CREATE TABLE IF NOT EXISTS docs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    text TEXT NOT NULL,
    created_date TIMESTAMP,
    rubrics TEXT[]
);
