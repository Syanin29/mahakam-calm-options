"""Options entrypoint that stages the prediction artifact for scoring."""
from pathlib import Path
import shutil

bundle_root = Path(__file__).resolve().parent
payload = bundle_root.joinpath("PREDICTED.json")
output_folder = Path("/output")
output_folder.mkdir(parents=True, exist_ok=True)
staged = output_folder.joinpath(payload.name)
shutil.copy2(payload, staged)
staged.chmod(0o644)
print(f"options artifact ready at {staged} size={staged.stat().st_size}")
