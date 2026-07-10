import os

for root, dirs, files in os.walk("."):
    for file in files:
        if file.endswith(".py"):
            path = os.path.join(root, file)
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                if "onboarding" in content.lower() or "onb" in content.lower():
                    print(f"Found 'onboarding' in {path}")
