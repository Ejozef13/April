"""Isolated synthetic retrieval service for dashboard validation."""
from pathlib import Path
import uvicorn
from april.config import Config
from april.rag import sync
from april.server import create_app
folder=Path('/tmp/docs')
folder.mkdir(exist_ok=True)
(folder/'policy.md').write_text('Claims intake requires a policy number.')
config=Config(port=8876,model='fixture-no-model',memory_enabled=False,automatic_web_search=False,rag_mode='fts',document_roots=[str(folder)],documents_index_path='/tmp/index')
sync(config)
uvicorn.run(create_app(config),host='127.0.0.1',port=config.port,access_log=False)
