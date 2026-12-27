
name: Iron Built Trend Discovery

on:
  workflow_dispatch:
  schedule:
    - cron: "30 11 * * *"

permissions:
  contents: read

jobs:
  discover:
    runs-on: ubuntu-latest
    timeout-minutes: 10

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Verify repository files
        run: |
          echo "Repository root:"
          pwd
          echo "Files:"
          ls -la
          echo "Discovery folder:"
          ls -la discovery
          test -f discovery/trending.py

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Run trend discovery
        env:
          YOUTUBE_API_KEY: ${{ secrets.YOUTUBE_API_KEY }}
        run: python ./discovery/trending.py
- name: Rank motivation trends
  run: python analysis/rank_trends.py
- name: Build content queue
  run: python analysis/build_content_queue.py
- name: Generate motivational scripts
  run: python production/generate_scripts.py
- name: Render motivational videos
  run: python production/render_video.py
      - name: Save discovery results
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: iron-built-trending-results
          path: data/trending.json
          if-no-files-found: warn
          retention-days: 7
