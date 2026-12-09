"""Copy local reports to Azure without overwriting cloud reports or deleting originals."""
from azure.core.exceptions import ResourceExistsError
from .config import load_backend_env
from .job_store import ROOT, save_cloud
from .models import Job

def main():
    load_backend_env()
    copied = skipped = 0
    for path in ROOT.glob('*.json'):
        job = Job.model_validate_json(path.read_text(encoding='utf-8'))
        if job.status not in ('complete', 'failed'):
            continue
        try:
            save_cloud(job, overwrite=False)
            copied += 1
        except ResourceExistsError:
            skipped += 1
    print(f'Copied {copied} reports; kept {skipped} existing cloud reports. Local files unchanged.')

if __name__ == '__main__':
    main()
