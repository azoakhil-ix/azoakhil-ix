# Maintaining the profile

GitHub displays the root README on the profile when azoakhil-ix/azoakhil-ix is public. Keep both SVG files under assets so the relative image links resolve.

The first push of the workflow to main starts a refresh. With Actions enabled, Refresh profile activity also runs daily at 06:23 UTC and can be started manually from the Actions tab on main.

The Python script uses the temporary GitHub Actions token to read the contribution calendar and count language bytes from public repositories owned by azoakhil-ix. It skips forks and this profile. The initial snapshot uses the public GitHub calendar and REST language counts.

Only assets/activity.svg is staged by the workflow. A failed API request leaves the previous graphic in Git. If publishing fails, check the run log, repository Actions permissions and branch rules. The workflow needs contents write access to push to main. No personal access token is required.
