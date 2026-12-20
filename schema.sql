CREATE TABLE anime (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    total_episodes INTEGER,
    image_url TEXT,
    ranking_priority INTEGER, created_at TEXT
);

CREATE TABLE media (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    media_type TEXT NOT NULL CHECK(media_type IN ('Movie', 'Series')),
    total_episodes INTEGER,
    image_url TEXT,
    ranking_priority INTEGER, created_at TEXT
);

CREATE TABLE genres (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    anime_id INTEGER NOT NULL UNIQUE,
    score INTEGER NOT NULL,
    review TEXT,
    FOREIGN KEY (anime_id) REFERENCES anime(id) ON DELETE CASCADE,
    CHECK (score BETWEEN 1 AND 10)
);

CREATE TABLE "media_ratings" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    media_id INTEGER UNIQUE,
    score INTEGER,
    review TEXT,
    FOREIGN KEY (media_id) REFERENCES media(id) ON DELETE CASCADE
);

CREATE TABLE anime_genres (
    anime_id INTEGER,
    genre_id INTEGER,
    PRIMARY KEY (anime_id, genre_id),
    FOREIGN KEY (anime_id) REFERENCES anime(id) ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES genres(id) ON DELETE CASCADE
);

CREATE TABLE "media_genres" (
    media_id INTEGER,
    genre_id INTEGER,
    PRIMARY KEY (media_id, genre_id),
    FOREIGN KEY (media_id) REFERENCES media(id) ON DELETE CASCADE,
    FOREIGN KEY (genre_id) REFERENCES genres(id) ON DELETE CASCADE
);

CREATE TABLE watchlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    anime_id INTEGER NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'Plan to Watch',
    episodes_watched INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (anime_id) REFERENCES anime(id) ON DELETE CASCADE,
    CHECK (status IN ('Watching', 'Completed', 'On Hold', 'Dropped', 'Plan to Watch')),
    CHECK (episodes_watched >= 0)
);

CREATE TABLE media_watchlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    media_id INTEGER NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'Plan to Watch',
    episodes_watched INTEGER DEFAULT NULL,

    FOREIGN KEY (media_id) REFERENCES media(id) ON DELETE CASCADE,

    CHECK (status IN ('Watching', 'Completed', 'On Hold', 'Dropped', 'Plan to Watch')),
    CHECK (episodes_watched IS NULL OR episodes_watched >= 0)
);