# Install the profile

Target repository: https://github.com/azoakhil-ix/azoakhil-ix

Review the files before publishing. The banner is an original design.

1. Extract this archive.
2. In your profile repository, replace the default README.md with the included README.md.
3. Upload assets/banner.svg and assets/activity.svg with those exact paths.
4. For automated statistics, add scripts/update_activity.py and .github/workflows/profile-activity.yml with the exact paths as well.
5. If Actions is enabled for the repository, open Actions → Refresh profile activity and run the workflow. It is also scheduled to refresh daily. A bot commits the generated SVG; no personal access token is required.
6. Review the resulting profile at https://github.com/azoakhil-ix.

The initial stats graphic intentionally shows that data has not yet been fetched. Language statistics are computed from public, owned, non-fork repositories, excluding the profile repository, using language bytes. The contribution heatmap uses GitHub's contribution calendar where accessible to the workflow token. If GitHub does not expose the calendar to the token, the graphic displays the verified language data and directs readers to GitHub's native contribution graph rather than making up activity.

The script and workflow can be reviewed before you enable them. INSTALL.md is just this guide and does not need to be uploaded to the repository.

No private credentials are included.
