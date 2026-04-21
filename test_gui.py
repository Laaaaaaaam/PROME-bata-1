import httpx
import re

r = httpx.get('http://localhost:8001/admin/', auth=('admin', 'admin123'))
modules = re.findall(r'<span class="module-label">([^<]+)</span>', r.text)
print('Modules found in HTML:', modules)
print('Total:', len(modules))
