"""My CS50 Final Project: AniTracker
AI used: VScode built in copilot, as well as ChatGPT
Built By Iain MacDougall"""

from multiprocessing.dummy import connection
from re import search
import sqlite3
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)
def get_db_connection():
    connection = sqlite3.connect("database.db")
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

@app.route("/")
def dashboard():
    connection = get_db_connection()
    continue_watching = connection.execute("""
    SELECT anime.id AS id, title, image_url, total_episodes, episodes_watched, score, 'Anime' AS category 
    FROM anime
    INNER JOIN watchlist ON anime.id = watchlist.anime_id
    LEFT JOIN ratings ON anime.id = ratings.anime_id
    WHERE watchlist.status = 'Watching'
    
    UNION ALL
    
    SELECT media.id AS id, title, image_url, total_episodes, episodes_watched, score, 'Media' AS category 
    FROM media
    INNER JOIN media_watchlist ON media.id = media_watchlist.media_id
    LEFT JOIN media_ratings ON media.id = media_ratings.media_id
    WHERE media_watchlist.status = 'Watching'
    
    ORDER BY episodes_watched DESC
    LIMIT 4""").fetchall()

    recently_added = connection.execute("""
        SELECT id, title, image_url, created_at, 'Anime' AS category
        FROM anime

        UNION ALL

        SELECT id, title, image_url, created_at, 'Media' AS category
        FROM media

        ORDER BY created_at DESC
        LIMIT 4""").fetchall()

    top_picks = connection.execute("""
    SELECT *
    FROM (
        SELECT anime.id, title, image_url, 'Anime' AS category,
            ranking_priority, score
        FROM anime
        INNER JOIN ratings ON anime.id = ratings.anime_id

        UNION ALL

        SELECT media.id, title, image_url, 'Media' AS category,
            ranking_priority, score
        FROM media
        INNER JOIN media_ratings ON media.id = media_ratings.media_id
    )

    ORDER BY score DESC,
            COALESCE(ranking_priority, 999999) ASC,
            title ASC

    LIMIT 4""").fetchall()
    connection.close()
    return render_template("dashboard.html", continue_watching=continue_watching, recently_added=recently_added, top_picks=top_picks)

#ANIME PAGES

@app.route("/anime")
def anime_list():
    
    sort = request.args.get("sort", "title")

    if sort not in ["title", "score", "total_episodes"]:
        sort = "title"

    direction = request.args.get("order", "asc")
    if direction not in ["asc", "desc"]:
        direction = "asc"

    search = request.args.get("search", "").strip()
    
    connection = get_db_connection()

    anime = connection.execute(f"""
    SELECT anime.id, anime.title, total_episodes, score, image_url, GROUP_CONCAT(genres.name, ', ') as genres
    FROM anime
    LEFT JOIN anime_genres ON anime.id = anime_genres.anime_id
    LEFT JOIN genres ON anime_genres.genre_id = genres.id
    LEFT JOIN ratings ON anime.id = ratings.anime_id
    WHERE title LIKE ?
    GROUP BY anime.id
    ORDER BY {sort} {direction}
    """, (f"%{search}%",)).fetchall()
    connection.close()

    return render_template("anime.html", anime=anime, sort=sort, direction=direction, search=search)

@app.route("/add_anime", methods=["GET", "POST"])
def add_anime():
    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        total_episodes = request.form["total_episodes"]
        image_url = request.form["image_url"]
        genres = request.form.getlist("genres")
        score = request.form["score"]

        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO anime (title, description, total_episodes, image_url, created_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (title, description, total_episodes, image_url))
        anime_id = cursor.lastrowid
        cursor.execute("""
                    INSERT INTO ratings (anime_id, score)
                    VALUES (?, ?)
                """, (anime_id, score))


        for genre_id in genres:
            cursor.execute("""
                INSERT INTO anime_genres (anime_id, genre_id)
                VALUES (?, ?)
            """, (anime_id, genre_id))

        connection.commit()
        connection.close()
        return redirect(url_for("anime_list"))
    else:
        connection = get_db_connection()
        genres = connection.execute("SELECT * FROM genres").fetchall()
        connection.close()
        return render_template("add_anime.html", genres=genres)

@app.route("/edit_anime/<int:anime_id>", methods=["GET", "POST"])
def edit_anime(anime_id):
    connection = get_db_connection()
    anime = connection.execute("SELECT * FROM anime LEFT JOIN ratings ON anime.id = ratings.anime_id WHERE anime.id = ?", (anime_id,)).fetchone()
    if anime is None:
        connection.close()
        return "Anime not found", 404
    
    genres = connection.execute("SELECT * FROM genres").fetchall()
    selected_genres = connection.execute("""
        SELECT genre_id FROM anime_genres WHERE anime_id = ?
    """, (anime_id,)).fetchall()
    selected_genre_ids = [genre['genre_id'] for genre in selected_genres]

    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        total_episodes = request.form["total_episodes"]
        image_url = request.form["image_url"]
        score = request.form["score"]
        new_genres = request.form.getlist("genres")

        # Update the anime details
        connection.execute("""
            UPDATE anime
            SET title = ?, description = ?, total_episodes = ?, image_url = ?
            WHERE id = ?
        """, (title, description, total_episodes, image_url, anime_id))

        # Update the score
        connection.execute("""
            UPDATE ratings
            SET score = ?
            WHERE anime_id = ?
        """, (score, anime_id))

        # Update the genres
        connection.execute("DELETE FROM anime_genres WHERE anime_id = ?", (anime_id,))
        for genre_id in new_genres:
            connection.execute("""
                INSERT INTO anime_genres (anime_id, genre_id)
                VALUES (?, ?)
            """, (anime_id, genre_id))

        connection.commit()
        connection.close()
        return redirect(url_for("anime_list"))
    else:
        connection.close()
        return render_template("edit_anime.html", anime=anime, genres=genres, selected_genre_ids=selected_genre_ids)

@app.route("/delete_anime/<int:anime_id>", methods=["POST"])
def delete_anime(anime_id):
    connection = get_db_connection()
    connection.execute("DELETE FROM anime WHERE id = ?", (anime_id,))
    connection.commit()
    connection.close()
    return redirect(url_for("anime_list"))

@app.route("/anime/<int:anime_id>")
def anime_details(anime_id):
    connection = get_db_connection()
    anime = connection.execute("""
    SELECT anime.id, anime.title, anime.description, total_episodes, score, image_url, GROUP_CONCAT(genres.name, ', ') as genres
    FROM anime
    LEFT JOIN anime_genres ON anime.id = anime_genres.anime_id
    LEFT JOIN genres ON anime_genres.genre_id = genres.id
    LEFT JOIN ratings ON anime.id = ratings.anime_id
    WHERE anime.id = ?
    GROUP BY anime.id
    """, (anime_id,)).fetchone()
    connection.close()

    if anime is None:
        return "Anime not found", 404
    return render_template("anime_details.html", anime=anime)

#GENRES PAGES

@app.route("/manage_genres", methods=["GET", "POST"])
def manage_genres():
    connection = get_db_connection()
    if request.method == "POST":
        new_genre = request.form["new_genre"]
        if new_genre:
            existing_genre = connection.execute(
                "SELECT id FROM genres WHERE name = ?",
                (new_genre,)
            ).fetchone()

            if new_genre and not existing_genre:
                connection.execute(
                    "INSERT INTO genres (name) VALUES (?)",
                    (new_genre,)
                )
                connection.commit()
            connection.close()
        return redirect(url_for("manage_genres"))
    else:
        search = request.args.get("search", "").strip()
        genres = connection.execute("SELECT * FROM genres WHERE name LIKE ?", (f"%{search}%",)).fetchall()
        connection.close()
        return render_template("manage_genres.html", genres=genres, search=search)

@app.route("/manage_genres/<int:genre_id>", methods=["POST"])
def delete_genre(genre_id):
    connection = get_db_connection()
    connection.execute("""
    DELETE FROM anime_genres
    WHERE genre_id = ?
    """, (genre_id,))
    connection.execute("DELETE FROM genres WHERE id = ?", (genre_id,))
    connection.commit()
    connection.close()
    return redirect(url_for("manage_genres"))

#MEDIA PAGES
@app.route("/media_list")
def media_list():
    
    sort = request.args.get("sort", "All")

    if sort not in ["All","Movie","Series"]:
        sort = "All"


    search = request.args.get("search", "").strip()
    
    connection = get_db_connection()

    media = connection.execute(f"""
    SELECT media.id, media.title, total_episodes, score, image_url, media.description, media_type, GROUP_CONCAT(genres.name, ', ') as genres
    FROM media
    LEFT JOIN media_genres ON media.id = media_genres.media_id
    LEFT JOIN genres ON media_genres.genre_id = genres.id
    LEFT JOIN media_ratings ON media.id = media_ratings.media_id
    WHERE title LIKE ? AND (media.media_type = ? OR ? = 'All')
    GROUP BY media.id
    """, (f"%{search}%", sort, sort)).fetchall()
    connection.close()

    return render_template("media.html", media=media, sort=sort, search=search)

@app.route("/add_media", methods=["GET", "POST"])
def add_media():
    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        total_episodes = request.form.get("total_episodes") or None
        image_url = request.form["image_url"]
        genres = request.form.getlist("genres")
        score = request.form["score"]
        media_type = request.form["media_type"]

        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO media (title, description, total_episodes, image_url, media_type, created_at)
            VALUES (?, ?, ?, ?, ?, CURRENT TIMESTAMP)
        """, (title, description, total_episodes, image_url, media_type))
        media_id = cursor.lastrowid
        cursor.execute("""
                    INSERT INTO media_ratings (media_id, score)
                    VALUES (?, ?)
                """, (media_id, score))


        for genre_id in genres:
            cursor.execute("""
                INSERT INTO media_genres (media_id, genre_id)
                VALUES (?, ?)
            """, (media_id, genre_id))

        connection.commit()
        connection.close()
        return redirect(url_for("media_list"))
    else:
        connection = get_db_connection()
        genres = connection.execute("SELECT * FROM genres").fetchall()
        connection.close()
        return render_template("add_media.html", genres=genres)

@app.route("/edit_media/<int:media_id>", methods=["GET", "POST"])
def edit_media(media_id):
    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        total_episodes = request.form.get("total_episodes") or None
        image_url = request.form["image_url"]
        genres = request.form.getlist("genres")
        score = request.form["score"]
        media_type = request.form["media_type"]

        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE media
            SET title = ?, description = ?, total_episodes = ?, image_url = ?, media_type = ?
            WHERE id = ?
        """, (title, description, total_episodes, image_url, media_type, media_id))
        cursor.execute("""
                    UPDATE media_ratings
                    SET score = ?
                    WHERE media_id = ?
                """, (score, media_id))


        cursor.execute("DELETE FROM media_genres WHERE media_id = ?", (media_id,))
        for genre_id in genres:
            cursor.execute("""
                INSERT INTO media_genres (media_id, genre_id)
                VALUES (?, ?)
            """, (media_id, genre_id))

        connection.commit()
        connection.close()
        return redirect(url_for("media_list"))
    else:
        connection = get_db_connection()
        media = connection.execute("SELECT * FROM media WHERE id = ?", (media_id,)).fetchone()
        genres = connection.execute("SELECT * FROM genres").fetchall()
        selected_genre_ids = [row[0] for row in connection.execute("SELECT genre_id FROM media_genres WHERE media_id = ?", (media_id,)).fetchall()]
        score = connection.execute("SELECT score FROM media_ratings WHERE media_id = ?", (media_id,)).fetchone()[0]
        connection.close()
        return render_template("edit_media.html", media=media, genres=genres, selected_genre_ids=selected_genre_ids, score=score)

@app.route("/delete_media/<int:media_id>", methods=["POST"])
def delete_media(media_id):
    connection = get_db_connection()
    connection.execute("DELETE FROM media WHERE id = ?", (media_id,))
    connection.commit()
    connection.close()
    return redirect(url_for("media_list"))

@app.route("/media/<int:media_id>")
def media_details(media_id):
    connection = get_db_connection()
    media = connection.execute("""
    SELECT media.id, media.title, media.description, media.total_episodes, media_ratings.score, 
    media.image_url, media.media_type, GROUP_CONCAT(genres.name, ', ') as genres
    FROM media
    LEFT JOIN media_genres ON media.id = media_genres.media_id
    LEFT JOIN genres ON media_genres.genre_id = genres.id
    LEFT JOIN media_ratings ON media.id = media_ratings.media_id
    WHERE media.id = ?
    GROUP BY media.id
    """, (media_id,)).fetchone()
    connection.close()

    if media is None:
        return "Media not found", 404
    return render_template("media_details.html", media=media)

#WATCHLIST PAGES

@app.route("/watchlist", methods=["GET"])
def watchlist():

    sort_options = {
        "title": "title",
        "score": "score",
        "status": "status",
        "total_episodes": "total_episodes",
        "episodes_watched": "episodes_watched"
    }

    sort = request.args.get("sort", "title")
    
    if sort not in sort_options:
            sort = "title"
    
    direction = request.args.get("order", "asc")
    if direction not in ["asc", "desc"]:
        direction = "asc"
    
    search = request.args.get("search", "").strip()
     
    connection = get_db_connection()
    watchlist_items = connection.execute(f"""
        SELECT anime.id, anime.title, anime.image_url, anime.total_episodes, ratings.score, watchlist.status, 
        watchlist.episodes_watched, 'Anime' AS media_type
        FROM watchlist
        INNER JOIN anime ON watchlist.anime_id = anime.id
        LEFT JOIN ratings ON anime.id = ratings.anime_id
        WHERE anime.title LIKE ?

        UNION ALL

        SELECT media.id, media.title, media.image_url, media.total_episodes, media_ratings.score, media_watchlist.status, 
        media_watchlist.episodes_watched, media.media_type
        FROM media_watchlist
        INNER JOIN media ON media_watchlist.media_id = media.id
        LEFT JOIN media_ratings ON media.id = media_ratings.media_id
        WHERE media.title LIKE ?
        ORDER BY {sort_options[sort]} {direction}
    """, (f"%{search}%", f"%{search}%")).fetchall()
    connection.close()

    completed_count = sum(
    1 for item in watchlist_items
    if item["status"] == "Completed"
)
    

    return render_template("watchlist.html", watchlist_items=watchlist_items, sort=sort, direction=direction, search=search, completed_count=completed_count )

@app.route("/add_to_watchlist/<int:anime_id>", methods=["POST"])
def add_to_watchlist(anime_id):
    connection = get_db_connection()

    existing_entry = connection.execute("""
        SELECT * FROM watchlist WHERE anime_id = ?
    """, (anime_id,)).fetchone()

    if existing_entry is None:
        connection.execute("""
            INSERT INTO watchlist (anime_id, status, episodes_watched)
            VALUES (?, 'Plan to Watch', 0)
        """, (anime_id,))
        connection.commit()

    connection.close()
    return redirect(url_for("watchlist"))

@app.route("/add_to_media_watchlist/<int:media_id>", methods=["POST"])
def add_to_media_watchlist(media_id):
    connection = get_db_connection()

    media = connection.execute("""
        SELECT media_type FROM media WHERE id = ?
    """, (media_id,)).fetchone()
    
    episodes_watched = None if media["media_type"] == "Movie" else 0

    existing_entry = connection.execute("""
        SELECT * FROM media_watchlist WHERE media_id = ?
    """, (media_id,)).fetchone()


    if existing_entry is None:
        connection.execute("""
            INSERT INTO media_watchlist (media_id, status, episodes_watched)
            VALUES (?, 'Plan to Watch', ?)
        """, (media_id, episodes_watched))
        connection.commit()

    connection.close()
    return redirect(url_for("watchlist"))

@app.route("/update_watched_episodes/<int:anime_id>", methods=["POST"])
def update_watched_episodes(anime_id):

    change = request.form.get("change", type=int)

    if change not in [1, -1]:
        return "Invalid change", 400

    connection = get_db_connection()

    anime = connection.execute("""
        SELECT watchlist.episodes_watched, anime.total_episodes
        FROM watchlist
        INNER JOIN anime ON watchlist.anime_id = anime.id
        WHERE anime.id = ?
    """, (anime_id,)).fetchone()

    if anime is None:
        connection.close()
        return "Watchlist entry not found", 404

    new_episodes_watched = anime["episodes_watched"] + change

    if new_episodes_watched < 0 or new_episodes_watched > anime["total_episodes"]:
        new_episodes_watched = anime["episodes_watched"]

    connection.execute("""
        UPDATE watchlist
        SET episodes_watched = ?
        WHERE anime_id = ?
    """, (new_episodes_watched, anime_id))

    connection.commit()
    connection.close()

    return redirect(url_for("watchlist"))

@app.route("/update_media_watchlist_status/<int:media_id>", methods=["POST"])
def update_media_watchlist_status(media_id):
    new_status = request.form.get("status")

    if new_status not in ["Watching", "Completed", "On Hold", "Dropped", "Plan to Watch"]:
        return "Invalid status", 400

    connection = get_db_connection()

    existing_status = connection.execute("""
        SELECT status FROM media_watchlist WHERE media_id = ?
    """, (media_id,)).fetchone()

    if existing_status["status"] == "Completed":
        media = connection.execute("""
            SELECT media_type FROM media WHERE id = ?
        """, (media_id,)).fetchone()
        episodes_watched = None if media["media_type"] == "Movie" else 0
        connection.execute("""
            UPDATE media_watchlist
            SET episodes_watched = ?
            WHERE media_id = ?
        """, (episodes_watched, media_id))
        
    connection.execute("""
        UPDATE media_watchlist
        SET status = ?
        WHERE media_id = ?
    """, (new_status, media_id))
    connection.commit()
    connection.close()

    return redirect(url_for("watchlist"))

@app.route("/update_watchlist_status/<int:anime_id>", methods=["POST"])
def update_watchlist_status(anime_id):
    new_status = request.form.get("status")

    if new_status not in ["Watching", "Completed", "On Hold", "Dropped", "Plan to Watch"]:
        return "Invalid status", 400

    connection = get_db_connection()

    existing_status = connection.execute("""
        SELECT status FROM watchlist WHERE anime_id = ?
    """, (anime_id,)).fetchone()

    if existing_status["status"] == "Completed":
        connection.execute("""
            UPDATE watchlist
            SET episodes_watched = 0
            WHERE anime_id = ?
        """, (anime_id,))
        
    connection.execute("""
        UPDATE watchlist
        SET status = ?
        WHERE anime_id = ?
    """, (new_status, anime_id))
    connection.commit()
    connection.close()

    return redirect(url_for("watchlist"))

@app.route("/update_media_watched_episodes/<int:media_id>", methods=["POST"])
def update_media_watched_episodes(media_id):
    change = request.form.get("change", type=int)

    if change not in [1, -1]:
        return "Invalid change", 400

    connection = get_db_connection()

    media = connection.execute("""
        SELECT media_watchlist.episodes_watched, media.total_episodes
        FROM media_watchlist
        INNER JOIN media ON media_watchlist.media_id = media.id
        WHERE media.id = ?
    """, (media_id,)).fetchone()

    if media is None:
        connection.close()
        return "Watchlist entry not found", 404

    new_episodes_watched = media["episodes_watched"] + change

    if new_episodes_watched < 0 or new_episodes_watched > media["total_episodes"]:
        new_episodes_watched = media["episodes_watched"]

    connection.execute("""
        UPDATE media_watchlist
        SET episodes_watched = ?
        WHERE media_id = ?
    """, (new_episodes_watched, media_id))

    connection.commit()
    connection.close()

    return redirect(url_for("watchlist"))

@app.route("/finish_media_watchlist/<int:media_id>", methods=["POST"])
def finish_media_watchlist(media_id):
    connection = get_db_connection()
    connection.execute("""
        UPDATE media_watchlist
        SET status = 'Completed', episodes_watched = (SELECT total_episodes FROM media WHERE id = ?)
        WHERE media_id = ?
    """, (media_id, media_id))
    connection.commit()
    connection.close()

    return redirect(url_for("watchlist"))

@app.route("/finish_watchlist/<int:anime_id>", methods=["POST"])
def finish_watchlist(anime_id):
    connection = get_db_connection()
    connection.execute("""
        UPDATE watchlist
        SET status = 'Completed', episodes_watched = (SELECT total_episodes FROM anime WHERE id = ?)
        WHERE anime_id = ?
    """, (anime_id, anime_id))
    connection.commit()
    connection.close()

    return redirect(url_for("watchlist"))

@app.route("/rankings")
def rankings():
    connection = get_db_connection()
    anime = connection.execute("""
        SELECT title, score, ranking_priority FROM anime
        INNER JOIN ratings ON anime.id = anime_id
        ORDER BY score DESC, COALESCE(ranking_priority, 999999) ASC
        LIMIT 5
        """).fetchall()
    
    media = connection.execute("""
        SELECT title, score, media_type, ranking_priority FROM media
        INNER JOIN media_ratings ON media.id = media_id
        ORDER BY score DESC, COALESCE(ranking_priority, 999999) ASC
        LIMIT 5
        """).fetchall()
    
    overall = connection.execute("""
        SELECT *
        FROM (
            SELECT title, score, 'Anime' AS category, ranking_priority
            FROM anime
            INNER JOIN ratings ON anime.id = anime_id

            UNION ALL

            SELECT title, score, media_type AS category, ranking_priority
            FROM media
            INNER JOIN media_ratings ON media.id = media_id
        )
        ORDER BY score DESC,
                COALESCE(ranking_priority, 999999) ASC,
                title ASC

        LIMIT 5
        """).fetchall()
    connection.close()
    
    return render_template("rankings.html",
        anime = anime,
        media = media,
        overall = overall
    )

@app.route("/manage_rankings")
def manage_rankings():
    connection = get_db_connection()
    anime = connection.execute("""
    SELECT id, title, ranking_priority
    FROM anime
    ORDER BY title ASC
    """).fetchall()
    
    media = connection.execute("""
    SELECT id, title, ranking_priority
        FROM media
        ORDER BY title ASC
        """).fetchall()
    connection.close()

    return render_template("manage_rankings.html", anime=anime, media=media)

@app.route("/update_anime_priorities", methods=["POST"])
def update_anime_priorities():
    
    connection = get_db_connection()
    
    ids = connection.execute("SELECT id FROM anime").fetchall()

    for row in ids:
        anime_id = row["id"]
        current_prio = request.form.get(f"priority_{anime_id}")
        current_prio = int(current_prio) if current_prio else None
            
        connection.execute("""
        UPDATE anime
        SET ranking_priority = ?
        WHERE anime.id = ?
        """, (current_prio, anime_id))

    connection.commit()
    connection.close()

    return redirect(url_for("manage_rankings"))

@app.route("/update_media_priorities", methods = ["POST"])
def update_media_priorities():
    
    connection = get_db_connection()
    
    ids = connection.execute("SELECT id FROM media").fetchall()

    for row in ids:
        media_id = row["id"]
        current_prio = request.form.get(f"priority_{media_id}")
        current_prio = int(current_prio) if current_prio else None
            
        connection.execute("""
        UPDATE media
        SET ranking_priority = ?
        WHERE media.id = ?
        """, (current_prio, media_id))

    connection.commit()
    connection.close()
    return redirect(url_for("manage_rankings"))


@app.route("/statistics")
def statistics():
    connection = get_db_connection()

    #Total watched counts
    total_anime = connection.execute("SELECT COUNT(*) FROM anime").fetchone()[0]
    total_media_movies = connection.execute("SELECT COUNT(*) FROM media WHERE media_type = 'Movie'").fetchone()[0]
    total_media_series = connection.execute("SELECT COUNT(*) FROM media WHERE media_type = 'Series'").fetchone()[0]
    total_watchlist_items = connection.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0] + connection.execute("SELECT COUNT(*) FROM media_watchlist").fetchone()[0]
    
    #Total episodes watched
    total_episodes_watched_anime = connection.execute("SELECT SUM(episodes_watched) FROM watchlist").fetchone()[0] or 0
    total_episodes_watched_series = connection.execute("SELECT SUM(episodes_watched) FROM media_watchlist INNER JOIN media ON media_watchlist.media_id = media.id WHERE media.media_type = 'Series'").fetchone()[0] or 0
    total_watched_episodes = total_episodes_watched_anime + total_episodes_watched_series

    total_episodes_anime = connection.execute("SELECT SUM(total_episodes) FROM anime").fetchone()[0] or 0
    total_episodes_series = connection.execute("SELECT SUM(total_episodes) FROM media WHERE media.media_type = 'Series'").fetchone()[0] or 0
    total_episodes = total_episodes_anime + total_episodes_series

    #Watchlist counts
    currently_watching = connection.execute("SELECT COUNT(*) FROM watchlist WHERE status = 'Watching'").fetchone()[0] + connection.execute("SELECT COUNT(*) FROM media_watchlist WHERE status = 'Watching'").fetchone()[0]
    plan_to_watch = connection.execute("SELECT COUNT(*) FROM watchlist WHERE status = 'Plan to Watch'").fetchone()[0] + connection.execute("SELECT COUNT(*) FROM media_watchlist WHERE status = 'Plan to Watch'").fetchone()[0]
    completed_anime = connection.execute("SELECT COUNT(*) FROM watchlist WHERE status = 'Completed'").fetchone()[0]
    completed_media = connection.execute("SELECT COUNT(*) FROM media_watchlist WHERE status = 'Completed'").fetchone()[0]
    completed_watchlist_items = completed_anime + completed_media

    watching_progress = (currently_watching / total_watchlist_items * 100) if total_watchlist_items > 0 else 0
    completed_percentage = (completed_watchlist_items / total_watchlist_items * 100) if total_watchlist_items > 0 else 0
    plan_to_watch_percentage = (plan_to_watch / total_watchlist_items * 100) if total_watchlist_items > 0 else 0

    #Average scores
    average_score_anime = connection.execute("SELECT AVG(score) FROM ratings").fetchone()[0] or 0
    average_score_media = connection.execute("SELECT AVG(score) FROM media_ratings").fetchone()[0] or 0
    average_score = connection.execute("SELECT AVG(score) FROM (SELECT score FROM ratings UNION ALL SELECT score FROM media_ratings)").fetchone()[0] or 0

    #Genre counts
    genres = connection.execute("""
        SELECT
            genres.name,
            COALESCE(anime_counts.anime_count, 0) AS anime_count,
            COALESCE(media_counts.media_count, 0) AS media_count,
            COALESCE(anime_counts.anime_count, 0) +
            COALESCE(media_counts.media_count, 0) AS total_count

        FROM genres

        LEFT JOIN (
            SELECT genre_id, COUNT(*) AS anime_count
            FROM anime_genres
            GROUP BY genre_id
        ) AS anime_counts ON genres.id = anime_counts.genre_id

        LEFT JOIN (
            SELECT genre_id, COUNT(*) AS media_count
            FROM media_genres
            GROUP BY genre_id
        ) AS media_counts ON genres.id = media_counts.genre_id

        ORDER BY total_count DESC
        LIMIT 4
    """).fetchall()

    all_genres = connection.execute("""
        SELECT
            genres.name,
            COALESCE(anime_counts.anime_count, 0) AS anime_count,
            COALESCE(media_counts.media_count, 0) AS media_count,
            COALESCE(anime_counts.anime_count, 0) +
            COALESCE(media_counts.media_count, 0) AS total_count

        FROM genres

        LEFT JOIN (
            SELECT genre_id, COUNT(*) AS anime_count
            FROM anime_genres
            GROUP BY genre_id
        ) AS anime_counts ON genres.id = anime_counts.genre_id

        LEFT JOIN (
            SELECT genre_id, COUNT(*) AS media_count
            FROM media_genres
            GROUP BY genre_id
        ) AS media_counts ON genres.id = media_counts.genre_id

        ORDER BY total_count DESC
    """).fetchall()
    all_genre_labels = []
    all_genre_counts= []
    for genre in all_genres:
        all_genre_labels.append(genre["name"])
        all_genre_counts.append(genre["total_count"])

    most_popular_genre_count = genres[0]["total_count"] if genres else 0
    total_genres = connection.execute("SELECT COUNT(*) FROM genres").fetchone()[0]
    genre_labels = []
    genre_counts= []
    for genre in genres:
        genre_labels.append(genre["name"])
        genre_counts.append(genre["total_count"])

    most_episodes = connection.execute("""
        SELECT title, total_episodes, image_url FROM anime
        UNION ALL
        SELECT title, total_episodes, image_url FROM media WHERE media_type = 'Series'
    """).fetchone()


    connection.close()

    return render_template(
        "statistics.html",
        total_anime=total_anime,
        total_media_movies=total_media_movies,
        total_media_series=total_media_series,
        total_watchlist_items=total_watchlist_items,
        currently_watching=currently_watching,
        plan_to_watch=plan_to_watch,
        completed_watchlist_items=completed_watchlist_items,
        watching_progress=watching_progress,
        completed_percentage=completed_percentage,
        plan_to_watch_percentage=plan_to_watch_percentage,
        average_score_anime=average_score_anime,
        average_score_media=average_score_media,
        average_score=average_score,
        total_episodes_watched_anime=total_episodes_watched_anime,
        total_episodes_watched_series=total_episodes_watched_series,
        total_watched_episodes=total_watched_episodes,
        total_episodes=total_episodes,
        total_episodes_anime=total_episodes_anime,
        total_episodes_series=total_episodes_series,
        genres=genres,
        most_popular_genre_count=most_popular_genre_count,
        total_genres=total_genres,
        most_episodes=most_episodes,
        genre_labels = genre_labels,
        genre_counts = genre_counts,
        all_genre_labels = all_genre_labels,
        all_genre_counts = all_genre_counts
    )





if __name__ == "__main__":
    app.run(debug=True)
