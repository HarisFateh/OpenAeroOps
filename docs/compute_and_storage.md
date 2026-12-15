# CSC Roihu and Allas compute/storage plan

## 1. Project and continuity

The active allocation remains **CSC project 2023075**. The previously recorded initial allocation was 60,000 CPU BU, 10,000 GPU BU and 30,000 storage BU. These are historical starting values, not verified remaining balances. Check current usage and allocation in MyCSC before large acquisition or training.

Keep the existing OpenAeroOps directories and environment intact. The new flight-level work uses a separate workspace:

- Active data: /scratch/project_2023075/aviognost
- Persistent code/project assets: /projappl/project_2023075/aviognost
- User upload staging: /users/harism/

The user normally uploads ZIP files to /users/harism/; copy them into the project scratch workspace before extraction and analysis.

## 2. What belongs where

| Location | Use | Important limitation |
|---|---|---|
| /users/harism | Small upload staging | Not the analysis workspace |
| /scratch/project_2023075 | Active datasets, temporary results, Slurm outputs | Temporary; inactive files may be removed under CSC policies |
| /projappl/project_2023075 | Code, environments, small persistent assets | Not a large raw-data store |
| Allas | Private backups and inactive research archives | Object storage; stage data to Roihu before processing |
| GitHub | Source code, docs, small permitted examples | Never commit raw or restricted third-party data |

CSC documents that Roihu scratch is temporary and files unused for 180 days may be automatically removed. CSC does not back up project disk areas. Maintain independent backups in Allas or another approved storage service.

## 3. Suggested workspace

    /scratch/project_2023075/aviognost/
      incoming/
      data/
        raw/
          adrr/
          finavia/
          fmi/
          copernicus/
        silver/
        gold/
      manifests/
      logs/
      models/
      results/
      simulations/

    /projappl/project_2023075/aviognost/
      configs/
      scripts/
      environments/

Keep original source archives immutable. Store normalized data separately. Use Parquet partitions based on actual query patterns and file sizes; do not create one tiny file per flight.

## 4. Allas workflow

On Roihu, CSC documents the Allas module and S3-based configuration:

    module load allas
    check-allas-connections
    rclone lsd s3allas-project_2023075:

If the project-specific endpoint is unavailable, configure the project connection:

    allas-conf project_2023075
    check-allas-connections
    rclone lsd s3allas-project_2023075:

Review the bucket list and project quota before upload. Do not overwrite or delete the previously confirmed OpenAeroOps backup. Keep AVIOGNOST snapshots in a clearly separated prefix or a new approved private bucket after confirming its availability.

Allas is object storage, not a POSIX working directory. Stage data to scratch for processing. Use checksums or rclone check to verify transfers. Do not use destructive sync or deletion commands during initial setup.

## 5. Resource policy

| Workload | Preferred resource |
|---|---|
| Download and file checks | Login node only for light tasks; use supported transfer methods |
| Large parsing and joins | CPU Slurm jobs |
| Geospatial indexing and feature generation | CPU, benchmark memory and I/O |
| Baselines and data validation | CPU |
| Trajectory pretraining | GPU after data audit |
| Temporal graph training | GPU after baseline and ablation design |
| Hyperparameter sweeps | Small controlled GPU/CPU arrays |
| Discrete-event simulation | CPU, parallelize independent scenarios |
| MILP/optimization | CPU; benchmark solver time and memory |

Before selecting a GPU partition or module, inspect the current Roihu environment and project instructions:

    module spider pytorch
    module spider cuda

Use the module versions available on Roihu at execution time; do not hard-code an old CUDA or PyTorch version without checking.

## 6. GPU experiment gate

Do not launch a large GPU job until:
- sample data passed integrity checks;
- target and prediction cutoff are defined;
- training/validation/test periods are fixed;
- a CPU baseline exists;
- input size and GPU memory requirements are estimated;
- checkpoint, log and output paths are set;
- experiment configuration and seed are recorded.

Run a small smoke test first, then one controlled experiment. Scale only after checking GPU utilization, memory, throughput and validation results.

## 7. Backup and retention

After a verified milestone, stage important manifests, code snapshots, metrics and permitted processed data to Allas. Keep the data licence/terms and source manifest alongside each archive. Verify the backup before removing any scratch copy. Never store credentials or API keys in GitHub or experiment logs.
