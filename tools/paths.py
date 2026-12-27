"""Where things are: the repository and the working folder beside it (set WORK for another place)."""
import os
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
WORK = os.path.join(os.path.abspath(os.environ.get("WORK", os.path.join(REPO, "..", "ankara-metro-work"))), "")
