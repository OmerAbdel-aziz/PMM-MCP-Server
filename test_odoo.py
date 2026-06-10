import sys
sys.path.insert(0, r'C:\Users\user\Desktop\nctr\PMM-MCP-Server')

from client import get_client

client = get_client()

try:
    uid = client.authenticate()
    print(f"[OK] Authentication successful! User ID: {uid}")
    
    # Test listing projects
    projects = client.search_read("project.project", fields=["id", "name", "partner_id"], limit=10)
    print(f"[OK] Found {len(projects)} projects:")
    for p in projects:
        print(f"   - ID {p['id']}: {p['name']}")
    
    # Test listing tasks
    tasks = client.search_read("project.task", fields=["id", "name", "project_id"], limit=5)
    print(f"[OK] Found {len(tasks)} tasks (sample):")
    for t in tasks:
        print(f"   - ID {t['id']}: {t['name']}")
        
except Exception as e:
    print(f"[ERROR] {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
