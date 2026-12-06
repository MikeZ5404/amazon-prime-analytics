CREATE TABLE IF NOT EXISTS contents (
 show_id text PRIMARY KEY, type text NOT NULL CHECK(type IN ('Movie','TV Show')),
 title text NOT NULL, director text, cast_members text, country text, date_added date,
 release_year integer NOT NULL CHECK(release_year BETWEEN 1888 AND 2026),
 rating text, duration text, listed_in text, description text,
 duration_minutes integer CHECK(duration_minutes > 0),
 seasons integer CHECK(seasons > 0), source_sha256 char(64) NOT NULL
);
CREATE TABLE IF NOT EXISTS genres (name text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS countries (name text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS content_genres (
 show_id text REFERENCES contents ON DELETE CASCADE,
 name text REFERENCES genres, PRIMARY KEY(show_id,name));
CREATE TABLE IF NOT EXISTS content_countries (
 show_id text REFERENCES contents ON DELETE CASCADE,
 name text REFERENCES countries, PRIMARY KEY(show_id,name));
CREATE TABLE IF NOT EXISTS etl_runs (
 id bigserial PRIMARY KEY, finished_at timestamptz NOT NULL DEFAULT now(), metrics jsonb NOT NULL);
CREATE INDEX IF NOT EXISTS contents_year_idx ON contents(release_year);
CREATE INDEX IF NOT EXISTS contents_rating_idx ON contents(rating);
CREATE INDEX IF NOT EXISTS contents_type_idx ON contents(type);
CREATE INDEX IF NOT EXISTS genres_name_idx ON content_genres(name);
CREATE INDEX IF NOT EXISTS countries_name_idx ON content_countries(name);

