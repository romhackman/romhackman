
import json
import urllib.request
import urllib.error
import html
import os

from pathlib import Path


# ==========================================
# CONFIGURATION
# ==========================================

USERNAME = "romhackman"

README = Path(__file__).parent.parent / "README.md"

API_URL = (
    f"https://api.github.com/users/{USERNAME}/repos"
    "?type=owner&sort=full_name&per_page=100&page="
)

START = "<!-- AUTO-REPOSITORIES-START -->"
END = "<!-- AUTO-REPOSITORIES-END -->"


# ==========================================
# GITHUB API REQUEST
# ==========================================

def github_request(url):

    token = os.environ.get("GITHUB_TOKEN")

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Repository-Indexer",
        "X-GitHub-Api-Version": "2022-11-28"
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(
        url,
        headers=headers
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


# ==========================================
# READ README
# ==========================================

def download_readme():

    print("\nLecture du README...")

    try:

        if not README.exists():
            raise FileNotFoundError("README.md introuvable.")

        content = README.read_text(encoding="utf-8")

        print("README chargé avec succès.")

        return content

    except Exception as error:

        print(f"Erreur de lecture : {error}")

        raise SystemExit(1)


# ==========================================
# GET PUBLIC REPOSITORIES
# ==========================================

def get_repositories():

    repositories = []
    page = 1

    print("\nRécupération des repositories...")

    while True:

        url = API_URL + str(page)

        try:
            data = github_request(url)

        except Exception as error:

            print(f"Erreur API : {error}")

            raise SystemExit(1)

        if not data:
            break

        repositories.extend(data)

        print(
            f"Page {page} : "
            f"{len(data)} repositories"
        )

        if len(data) < 100:
            break

        page += 1

    # Conserver uniquement les repositories publics
    repositories = [
        repo for repo in repositories
        if not repo["private"]
    ]

    # Tri alphabétique
    repositories.sort(
        key=lambda repo: repo["name"].lower()
    )

    return repositories


# ==========================================
# GET REPOSITORY LANGUAGES
# ==========================================

def get_languages(repository):

    url = (
        f"https://api.github.com/repos/"
        f"{USERNAME}/{repository['name']}/languages"
    )

    try:

        languages = github_request(url)

        if not languages:
            return {}

        return languages

    except urllib.error.HTTPError as error:

        print(
            f"Impossible de récupérer les langages "
            f"de {repository['name']} : HTTP {error.code}"
        )

        return {}

    except Exception as error:

        print(
            f"Erreur pour {repository['name']} : {error}"
        )

        return {}


# ==========================================
# GENERATE HTML / MARKDOWN TABLE
# ==========================================

def generate_menu(repositories):

    lines = [
        START,
        "",
        "<details>",
        "",
        "<summary>",
        (
            "<strong>My Public Repositories "
            f"({len(repositories)})</strong>"
        ),
        "</summary>",
        "",
        "| Repository | Description | Languages |",
        "|:---|:---|:---|"
    ]

    for index, repo in enumerate(repositories, start=1):

        name = html.escape(repo["name"])

        url = html.escape(
            repo["html_url"],
            quote=True
        )

        description = html.escape(
            repo.get("description") or "No description"
        )

        # Éviter de casser les colonnes Markdown
        description = (
            description
            .replace("|", "&#124;")
            .replace("\n", " ")
            .replace("\r", " ")
        )

        print(
            f"[{index}/{len(repositories)}] "
            f"Analyse de {repo['name']}..."
        )

        languages = get_languages(repo)

        if languages:

            sorted_languages = sorted(
                languages.items(),
                key=lambda item: item[1],
                reverse=True
            )

            language_names = [
                html.escape(language)
                for language, size in sorted_languages
            ]

            language_text = ", ".join(language_names)

        else:

            language_text = "No language detected"

        lines.append(
            f"| [{name}]({url}) "
            f"| {description} "
            f"| {language_text} |"
        )

    lines.extend([
        "",
        "</details>",
        "",
        END
    ])

    return "\n".join(lines)


# ==========================================
# UPDATE README CONTENT
# ==========================================

def update_readme(content, menu):

    has_start = START in content
    has_end = END in content

    if has_start != has_end:

        print("Erreur : marqueurs incomplets.")

        return None

    if has_start:

        before, remaining = content.split(START, 1)

        _, after = remaining.split(END, 1)

        content = (
            before.rstrip()
            + "\n\n"
            + menu
        )

        if after.strip():

            content += (
                "\n\n"
                + after.lstrip()
            )

    else:

        content = (
            content.rstrip()
            + "\n\n"
            + menu
            + "\n"
        )

    return content


# ==========================================
# SAVE README
# ==========================================

def save_readme(content):

    README.write_text(
        content,
        encoding="utf-8"
    )

    print(
        f"\nREADME enregistré : {README}"
    )


# ==========================================
# MAIN
# ==========================================

def main():

    print("=" * 55)
    print(" GITHUB REPOSITORY LANGUAGE INDEXER")
    print("=" * 55)

    # 1. Read README
    original_readme = download_readme()

    # 2. Get repositories
    repositories = get_repositories()

    print(
        f"\nRepositories publics : {len(repositories)}"
    )

    if not repositories:

        print("Aucun repository trouvé.")

        return

    # 3. Generate index
    menu = generate_menu(repositories)

    # 4. Update README
    updated_readme = update_readme(
        original_readme,
        menu
    )

    if updated_readme is None:
        return

    # 5. Save automatically
    print("\nGénération terminée.")

    save_readme(updated_readme)

    print("\nTerminé avec succès !")


if __name__ == "__main__":
    main()
