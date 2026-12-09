"""Local completed-report persistence. No credentials or uploaded media bytes."""
import os
from pathlib import Path
from .models import Job
from .storage import AzureBlobStorage
from azure.storage.blob import ContentSettings

ROOT = Path(__file__).resolve().parents[1] / '.local' / 'jobs'

def cloud_reports():
    mode = os.getenv('REPORT_STORAGE_MODE', 'local')
    if mode not in ('local', 'azure'):
        raise ValueError('REPORT_STORAGE_MODE must be local or azure')
    return mode == 'azure'

def save_cloud(job, overwrite=True):
    storage = AzureBlobStorage.from_env()
    try:
        storage.container.upload_blob('reports/' + job.id + '.json', job.model_dump_json().encode('utf-8'),
            overwrite=overwrite, content_settings=ContentSettings(content_type='application/json'))
    finally:
        storage.close()

def save_job(job: Job):
    if os.getenv('PYTEST_CURRENT_TEST'):
        return
    if cloud_reports():
        save_cloud(job)
        return
    ROOT.mkdir(parents=True, exist_ok=True)
    target = ROOT / f'{job.id}.json'
    temp = target.with_suffix('.tmp')
    temp.write_text(job.model_dump_json(), encoding='utf-8')
    temp.replace(target)

def load_jobs():
    if os.getenv('PYTEST_CURRENT_TEST'):
        return {}
    result = {}
    if cloud_reports():
        storage = AzureBlobStorage.from_env()
        try:
            for blob in storage.container.list_blobs(name_starts_with='reports/'):
                if not blob.name.endswith('.json'):
                    continue
                try:
                    job = Job.model_validate_json(storage.container.download_blob(blob.name).readall())
                    if job.status in ('complete', 'failed'):
                        result[job.id] = job
                except ValueError:
                    continue
            return result
        finally:
            storage.close()
    for path in ROOT.glob('*.json'):
        try:
            job = Job.model_validate_json(path.read_text(encoding='utf-8'))
            if job.status in ('complete', 'failed'):
                result[job.id] = job
        except (ValueError, OSError):
            continue
    return result
