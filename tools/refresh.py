"""Refresh static discovery files and run the link and SEO checks before deploying."""
from pathlib import Path
import subprocess
import sys

tools = Path(__file__).resolve().parent
for script in ('reindex.py', 'sitemap.py', 'check.py', 'check_seo.py'):
    subprocess.run([sys.executable, str(tools / script)], cwd=tools.parent, check=True)
