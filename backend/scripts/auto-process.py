#!/usr/bin/env python3
"""
Auto-process script for movie database.
This script connects to a movie management API and retrieves unprocessed movies.
"""

import argparse
import re
import sys
from pathlib import Path

import requests


def test_api_connection(server_url):
    """
    Test connection to the movie management API.

    Args:
        server_url (str): Base URL of the API server

    Returns:
        bool: True if connection successful, False otherwise
    """
    try:
        # Test with a simple endpoint to check if server is accessible
        test_url = f"{server_url.rstrip('/')}/movies"
        response = requests.get(test_url, params={"limit": 1}, timeout=10)
        response.raise_for_status()
        return True
    except requests.exceptions.RequestException as e:
        print(f"Error connecting to API server: {e}")
        return False


def get_unprocessed_movies(server_url):
    """
    Retrieve all unprocessed movies from the API.

    Args:
        server_url (str): Base URL of the API server

    Returns:
        list: List of dictionaries containing movie data for unprocessed movies
    """
    try:
        # Make API request to get unprocessed movies
        api_url = f"{server_url.rstrip('/')}/movies"
        params = {"unprocessed_only": "true"}
        response = requests.get(api_url, params=params, timeout=30)
        response.raise_for_status()

        # Parse JSON response
        movies_data = response.json()

        # Extract id and filename from each movie
        unprocessed_movies = []
        for movie in movies_data:
            if "id" in movie and "filename" in movie:
                unprocessed_movies.append((movie["id"], movie["filename"]))

        return unprocessed_movies
    except requests.exceptions.RequestException as e:
        print(f"Error querying API: {e}")
        return []
    except (KeyError, ValueError) as e:
        print(f"Error parsing API response: {e}")
        return []


def get_all_actors(server_url):
    """
    Retrieve all actors from the API and return as a name->id dictionary.

    Args:
        server_url (str): Base URL of the API server

    Returns:
        dict: Dictionary mapping actor names to their IDs
    """
    try:
        # Make API request to get all actors
        api_url = f"{server_url.rstrip('/')}/actors"
        response = requests.get(api_url, timeout=30)
        response.raise_for_status()

        # Parse JSON response
        actors_data = response.json()

        # Create name->id mapping
        actors_dict = {}
        for actor in actors_data:
            if "id" in actor and "name" in actor:
                actors_dict[actor["name"]] = actor["id"]

        return actors_dict
    except requests.exceptions.RequestException as e:
        print(f"Error fetching actors from API: {e}")
        return {}
    except (KeyError, ValueError) as e:
        print(f"Error parsing actors API response: {e}")
        return {}


def create_actor(server_url, actor_name):
    """
    Create a new actor via the API.

    Args:
        server_url (str): Base URL of the API server
        actor_name (str): Name of the actor to create

    Returns:
        dict: Actor data with id and name, or None if creation failed
    """
    try:
        # Make API request to create actor
        api_url = f"{server_url.rstrip('/')}/actors"
        payload = {"name": actor_name}
        response = requests.post(api_url, json=payload, timeout=30)
        response.raise_for_status()

        # Parse JSON response
        actor_data = response.json()

        if "id" in actor_data and "name" in actor_data:
            return actor_data
        else:
            print(f"Invalid response format when creating actor '{actor_name}'")
            return None

    except requests.exceptions.RequestException as e:
        print(f"Error creating actor '{actor_name}': {e}")
        return None
    except (KeyError, ValueError) as e:
        print(f"Error parsing create actor response: {e}")
        return None


def ensure_actors_exist(server_url, actor_names, actors_cache):
    """
    Ensure all actors exist in the database, creating them if necessary.

    Args:
        server_url (str): Base URL of the API server
        actor_names (list): List of actor names to ensure exist
        actors_cache (dict): Current cache of actor name->id mappings

    Returns:
        dict: Updated actors cache with any newly created actors
    """
    updated_cache = actors_cache.copy()

    for actor_name in actor_names:
        if actor_name not in updated_cache:
            print(f"Actor '{actor_name}' not found in database, creating...")

            # Create the actor
            new_actor = create_actor(server_url, actor_name)
            if new_actor:
                updated_cache[new_actor["name"]] = new_actor["id"]
                print(f"✓ Created actor '{actor_name}' with ID {new_actor['id']}")
            else:
                print(f"✗ Failed to create actor '{actor_name}'")
        else:
            print(f"✓ Actor '{actor_name}' exists with ID {updated_cache[actor_name]}")

    return updated_cache


def associate_movie_actors(server_url, movie_id, actor_ids):
    """
    Associate actors with a movie using the movie_actor endpoint.

    Args:
        server_url (str): Base URL of the API server
        movie_id (int): ID of the movie
        actor_ids (list): List of actor IDs to associate with the movie

    Returns:
        tuple: (success_count, total_count) indicating how many associations succeeded
    """
    success_count = 0
    total_count = len(actor_ids)

    api_url = f"{server_url.rstrip('/')}/movie_actor"

    for actor_id in actor_ids:
        try:
            params = {"movie_id": int(movie_id), "actor_id": int(actor_id)}

            response = requests.post(api_url, params=params, timeout=30)
            response.raise_for_status()

            # Success if we get a 200 response
            success_count += 1
            print(f"✓ Associated movie {movie_id} with actor {actor_id}")

        except requests.exceptions.RequestException as e:
            # Try to get more details from the response if available
            error_msg = str(e)
            if hasattr(e, "response") and e.response is not None:
                try:
                    error_detail = e.response.json()
                    if "detail" in error_detail:
                        error_msg = f"{e} - {error_detail['detail']}"
                except (ValueError, KeyError):
                    pass  # Use the original error message if we can't parse JSON

            print(
                f"✗ Failed to associate movie {movie_id} with actor "
                f"{actor_id}: {error_msg}"
            )

    return success_count, total_count


def get_all_studios(server_url):
    """
    Retrieve all studios from the API and return as a name->id dictionary.

    Args:
        server_url (str): Base URL of the API server

    Returns:
        dict: Dictionary mapping studio names to their IDs
    """
    try:
        # Make API request to get all studios
        api_url = f"{server_url.rstrip('/')}/studios"
        response = requests.get(api_url, timeout=30)
        response.raise_for_status()

        # Parse JSON response
        studios_data = response.json()

        # Create name->id mapping
        studios_dict = {}
        for studio in studios_data:
            if "id" in studio and "name" in studio:
                studios_dict[studio["name"]] = studio["id"]

        return studios_dict
    except requests.exceptions.RequestException as e:
        print(f"Error fetching studios from API: {e}")
        return {}
    except (KeyError, ValueError) as e:
        print(f"Error parsing studios API response: {e}")
        return {}


def update_movie_name(server_url, movie_id, movie_name, studio_id):
    """
    Update a movie's name via the API.

    Args:
        server_url (str): Base URL of the API server
        movie_id (int): ID of the movie to update
        movie_name (str): New name for the movie
        studio_id (int): ID of the studio

    Returns:
        bool: True if update was successful, False otherwise
    """
    try:
        # Make API request to update movie
        api_url = f"{server_url.rstrip('/')}/movies/{movie_id}"
        payload = {"name": movie_name, "studio_id": int(studio_id)}
        response = requests.put(api_url, json=payload, timeout=30)
        response.raise_for_status()

        print(
            f"✓ Updated movie {movie_id} name to '{movie_name}' "
            f"with studio ID {studio_id}"
        )
        return True

    except requests.exceptions.RequestException as e:
        # Try to get more details from the response if available
        error_msg = str(e)
        if hasattr(e, "response") and e.response is not None:
            try:
                error_detail = e.response.json()
                if "detail" in error_detail:
                    error_msg = f"{e} - {error_detail['detail']}"
            except (ValueError, KeyError):
                pass  # Use the original error message if we can't parse JSON

        print(f"✗ Failed to update movie {movie_id}: {error_msg}")
        return False


def clean_filename(filename):
    """
    Remove file extension and clean up the filename.

    Args:
        filename (str): Original filename

    Returns:
        str: Cleaned filename without extension
    """
    # Remove file extension
    name_without_ext = Path(filename).stem
    return name_without_ext


def parse_actors(actor_string):
    """
    Parse actor names from a string, handling multiple separators.

    Args:
        actor_string (str): String containing actor names

    Returns:
        list: List of cleaned actor names
    """
    if not actor_string.strip():
        return []

    # Replace different separators with commas for consistent splitting
    # Handle 'and' (but not parts of names), '&', and existing commas
    actor_string = re.sub(r"\s+and\s+", ",", actor_string, flags=re.IGNORECASE)
    actor_string = re.sub(r"\s*&\s*", ",", actor_string)

    # Split by commas and clean up each actor name
    actors = []
    for actor in actor_string.split(","):
        actor = actor.strip()
        if actor:  # Only add non-empty names
            actors.append(actor)

    return actors


def parse_movie_filename(filename):
    """
    Parse movie name and actors from filename.
    Expected format: "Movie Name - Actor1, Actor2 & Actor3.ext"

    Args:
        filename (str): The movie filename

    Returns:
        tuple: (movie_name, actors_list, success)
               movie_name (str): Extracted movie name or None
               actors_list (list): List of actor names or empty list
               success (bool): True if parsing was successful
    """
    # Clean the filename (remove extension)
    clean_name = clean_filename(filename)

    # Look for a dash that separates movie name from actors
    # The dash may have whitespace around it
    dash_pattern = r"\s*-\s*"

    if re.search(dash_pattern, clean_name):
        # Split on the first occurrence of the dash pattern
        parts = re.split(dash_pattern, clean_name, 1)

        if len(parts) == 2:
            movie_name = parts[0].strip()
            actor_part = parts[1].strip()

            # Parse actors from the second part
            actors = parse_actors(actor_part)

            # Consider it successful if we have a movie name and at least one actor
            success = bool(movie_name and actors)

            return movie_name, actors, success

    # If no dash found or parsing failed, return failure
    return None, [], False


def process_movie_data(movie_id, filename):
    """
    Process a single movie's filename to extract movie name and actors.

    Args:
        movie_id (int): Movie ID from database
        filename (str): Movie filename to parse

    Returns:
        dict: Dictionary containing parsed movie data or None if parsing failed
    """
    movie_name, actors, success = parse_movie_filename(filename)

    if success:
        return {
            "id": movie_id,
            "filename": filename,
            "movie_name": movie_name,
            "actors": actors,
        }
    else:
        print(f"WARNING: Could not parse filename for ID {movie_id}: {filename}")
        return None


def main():
    """
    Main function to parse arguments and execute the script.
    """
    # Set up command line argument parsing
    parser = argparse.ArgumentParser(
        description="Process unprocessed movies from movie management API"
    )
    parser.add_argument(
        "studio", help="Name of the studio to associate with processed movies"
    )
    parser.add_argument(
        "--server",
        default="http://localhost:8000",
        help="Base URL of the movie management API server "
        "(default: http://localhost:8000)",
    )

    # Parse arguments
    args = parser.parse_args()

    # Test API connection
    print(f"Connecting to API server: {args.server}")
    if not test_api_connection(args.server):
        print(
            "Failed to connect to API server. "
            "Please check the server URL and try again."
        )
        sys.exit(1)

    # Get unprocessed movies
    print("Retrieving unprocessed movies from API...")
    unprocessed_movies = get_unprocessed_movies(args.server)

    # Load actors cache
    print("Loading actors from database...")
    actors_cache = get_all_actors(args.server)
    print(f"Loaded {len(actors_cache)} actors from database")

    # Load studios and validate the specified studio
    print("Loading studios from database...")
    studios_cache = get_all_studios(args.server)
    print(f"Loaded {len(studios_cache)} studios from database")

    if args.studio not in studios_cache:
        print(f"Error: Studio '{args.studio}' not found in database.")
        print("Available studios:")
        for studio_name in sorted(studios_cache.keys()):
            print(f"  - {studio_name}")
        sys.exit(1)

    studio_id = studios_cache[args.studio]
    print(f"Using studio '{args.studio}' with ID {studio_id}")

    # Process and display results
    if unprocessed_movies:
        print(f"Found {len(unprocessed_movies)} unprocessed movies:")
        print("=" * 70)

        processed_count = 0
        failed_count = 0
        accepted_count = 0
        rejected_count = 0

        for movie_id, filename in unprocessed_movies:
            movie_data = process_movie_data(movie_id, filename)

            if movie_data:
                processed_count += 1
                print(f"\nID: {movie_data['id']}")
                print(f"Full Filename: {movie_data['filename']}")
                print(f"Movie Name: \"{movie_data['movie_name']}\"")
                print("Actors:")
                for actor in movie_data["actors"]:
                    print(f'  "{actor}"')
                print("-" * 50)

                # Prompt for user confirmation
                while True:
                    prompt = "Does this parsing look correct? (y/n/q): "
                    response = input(prompt).lower().strip()
                    if response in ["y", "yes"]:
                        accepted_count += 1
                        print("✓ Accepted")

                        # Ensure all actors exist in the database
                        print("Checking/creating actors in database...")
                        actors_cache = ensure_actors_exist(
                            args.server, movie_data["actors"], actors_cache
                        )

                        # Get actor IDs for association
                        actor_ids = []
                        for actor_name in movie_data["actors"]:
                            if actor_name in actors_cache:
                                actor_ids.append(actors_cache[actor_name])
                            else:
                                print(
                                    f"Warning: Could not get ID for actor "
                                    f"'{actor_name}'"
                                )

                        print(f"Actor IDs for this movie: {actor_ids}")

                        # Associate actors with the movie
                        if actor_ids:
                            print("Associating actors with movie...")
                            success_count, total_count = associate_movie_actors(
                                args.server, movie_data["id"], actor_ids
                            )
                            print(
                                f"✓ Successfully associated {success_count}/"
                                f"{total_count} actors with movie {movie_data['id']}"
                            )
                        else:
                            print("No actor IDs available for association")

                        # Update movie name
                        print(f"Updating movie name to '{movie_data['movie_name']}'...")
                        update_success = update_movie_name(
                            args.server,
                            movie_data["id"],
                            movie_data["movie_name"],
                            studio_id,
                        )

                        if update_success:
                            print("✓ Movie processing completed successfully!")
                        else:
                            print("✗ Movie processing completed with errors")

                        break
                    elif response in ["n", "no"]:
                        rejected_count += 1
                        print("✗ Rejected")
                        break
                    elif response in ["q", "quit"]:
                        print("\nQuitting early...")
                        print("\nPARTIAL SUMMARY:")
                        print(f"Successfully parsed: {processed_count}")
                        print(f"Accepted: {accepted_count}")
                        print(f"Rejected: {rejected_count}")
                        print(f"Failed to parse: {failed_count}")
                        return
                    else:
                        print(
                            "Please enter 'y' for yes, 'n' for no, " "or 'q' to quit."
                        )

                print("=" * 70)
            else:
                failed_count += 1

        # Summary
        print("\nSUMMARY:")
        print(f"Successfully parsed: {processed_count}")
        print(f"Accepted by user: {accepted_count}")
        print(f"Rejected by user: {rejected_count}")
        print(f"Failed to parse: {failed_count}")
        print(f"Total movies: {len(unprocessed_movies)}")
    else:
        print("No unprocessed movies found.")


if __name__ == "__main__":
    main()
