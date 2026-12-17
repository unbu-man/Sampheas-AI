"""Build the portable archive from explicitly selected project sources."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1]
PATTERNS = {
    '': ['COMMANDS.md','demo.py','Dockerfile','compose.yaml','compose.colab.yaml','.dockerignore','.gitignore','requirements-web.txt'],
    'web': ['index.html','package.json','package-lock.json','src/*.jsx','src/*.js','src/*.css'],
    'sampheas_ai': ['*.py','voice_*.psv','feedback_rules*.json','knowledge/*.md'],
    'deploy': ['colab_demo.py','colab_setup.py','colab_load.py','check_model.py','model.py','adapter.py','run_web.py','colab_job.py','package_demo.py'],
    'output': ['sampheas_dataset_v2/interview_questions.csv','sampheas_dataset_v3/interview_questions.csv',
               'sampheas_dataset_v3_expansion/practice/*.md','pdf/Inside-Sampheas-AI.pdf'],
    'output/inside-sampheas': ['Inside-Sampheas.html','replay.py','template.html'],
    'output/gemma_round2': ['Gemma-T4-Round-2.ipynb','gemma-feedback-adapter/adapter_model.safetensors',
        'gemma-feedback-adapter/adapter_config.json','train.py','setup.py','train.json','validation.json','test.json',
        'dataset-manifest.json','Khmer-training.md','feedback-results.json','plot_feedback_losses.py',
        'gemma-feedback-training-validation-loss.png'],
    'output/holdout170': ['Sampheas-AI-170.ipynb','Sampheas-AI-170-report.html','setup.py','run170.py','before/feedback_review.py',
        'before/career.py','scoring.md','scored.json','results.jsonl','cases.json','inputs.json','lock.json','bundle.zip','verified-summary.txt'],
}
if __name__=='__main__':
    archive=ROOT/'output/Sampheas-Docker-Colab.zip'
    files=[]
    for folder,patterns in PATTERNS.items():
        for pattern in patterns:
            paths=sorted((ROOT/folder).glob(pattern))
            if not paths or any(p.is_symlink() or not p.is_file() for p in paths):
                raise SystemExit('Check package input '+folder+'/'+pattern)
            files.extend(paths)
    with ZipFile(archive,'w',ZIP_DEFLATED) as z:
        for path in files:
            z.write(path, 'Sampheas-Docker-Colab/'+str(path.relative_to(ROOT)))
    with ZipFile(archive) as z:
        if z.testzip(): raise SystemExit('Archive verification failed')
    print(archive,len(files),'files',archive.stat().st_size,'bytes')
