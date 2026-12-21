import json
import os
from urllib.request import urlopen

url = os.environ["TRAINER_HTTP"] + "/values"
with urlopen(url, timeout=2) as response:
    values = json.load(response)
mean = sum(values) / len(values)
print(mean)
