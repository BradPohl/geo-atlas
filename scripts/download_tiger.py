import requests
import os

uri = 'https://www2.census.gov/geo/tiger/TIGER'
year = '2025'
grain = 'state'
email='bpohlman54@gmail.com'





uri = f'{uri}{year}/{grain.upper()}/tl_{year}_us_{grain}.zip'


print(uri)
# urlretrieve(uri, f'data/tiger_{grain}')


# with urllib.request.urlopen('https://www2.census.gov/geo/tiger/TIGER2025/STATE/') as response:
#     print(response.read())

headers = {
    'User-Agent':'My user agent 1.0',
    'From': email
}
r = requests.get(uri, headers=headers)
print(r.encoding, r.status_code, r.headers.get('Content-Type'), r.headers.get('Content-Length'))
if r.status_code == 200:
    destination = f'data/tiger{grain}'
    filename = f'tl_{year}_us_{grain}.zip'
    directory = os.makedirs(destination, exist_ok=True)
    filename = os.path.join(destination, filename)
    with open(filename, mode='wb') as file:
        file.write(r.content)
else:
    print(f'Status Code: {r.status_code} | {uri}')