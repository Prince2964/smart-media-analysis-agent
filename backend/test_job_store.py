from . import job_store
from .models import Job

def test_reports_survive_reload(tmp_path,monkeypatch):
    monkeypatch.setenv('REPORT_STORAGE_MODE','local')
    monkeypatch.setattr(job_store,'ROOT',tmp_path)
    monkeypatch.delenv('PYTEST_CURRENT_TEST',raising=False)
    job=Job(id='safe-id',source_type='image',source_name='image',status='failed',error='test')
    job_store.save_job(job)
    assert job_store.load_jobs()[job.id].error=='test'


def test_cloud_reports_survive_reload_without_local_files(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import pytest
    monkeypatch.delenv('PYTEST_CURRENT_TEST', raising=False)
    monkeypatch.setenv('REPORT_STORAGE_MODE', 'azure')
    monkeypatch.setattr(job_store, 'ROOT', tmp_path)
    blobs = {}
    class Container:
        def upload_blob(self, name, data, **kwargs): blobs[name] = data
        def list_blobs(self, **kwargs): return [SimpleNamespace(name=n) for n in blobs]
        def download_blob(self, name): return SimpleNamespace(readall=lambda: blobs[name])
    storage = SimpleNamespace(container=Container(), close=lambda: None)
    monkeypatch.setattr(job_store.AzureBlobStorage, 'from_env', lambda: storage)
    job = Job(id='cloud-id', source_type='image', source_name='image', status='failed', error='test')
    job_store.save_job(job)
    assert job_store.load_jobs()[job.id] == job
    assert not list(tmp_path.iterdir())
    def unavailable(): raise RuntimeError('Storage unavailable')
    monkeypatch.setattr(job_store.AzureBlobStorage, 'from_env', unavailable)
    with pytest.raises(RuntimeError): job_store.save_job(job)
    with pytest.raises(RuntimeError): job_store.load_jobs()
