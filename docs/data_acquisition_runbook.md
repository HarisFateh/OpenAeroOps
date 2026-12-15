# ADRR acquisition and first-sample runbook

**Purpose:** obtain and audit a small authorised sample before planning large-scale ingestion.  
**Do not download the full archive yet.**

## Step 1 — Request access

1. Open the [EUROCONTROL Aviation Data Repository for Research (ADRR)](https://www.eurocontrol.int/dashboard/aviation-data-research).
2. Register or sign in to OneSky Online using an academic or professional email.
3. Open **Manage** and locate **Aviation Data Repository for Research (ADRR)**.
4. Submit the subscription/access request.
5. Wait for approval.
6. Read and accept the current ADRR Terms of Use before downloading.
7. Download the official metadata guide and one small sample extract.

ADRR provides detailed flight information, planned and actual trajectories, airspace structure and route-network information. The actual fields, coverage and download options must be confirmed from the metadata and the authorised account. Do not assume a sample contains every field.

## Step 2 — Record what you downloaded

Before transferring the archive, note:
- exact dataset/product name;
- selected date range and geographic scope;
- download date;
- metadata guide version/date;
- terms accepted and any restrictions;
- exact archive filename and file size.

Do not upload the archive to a public GitHub repository or Hugging Face dataset.

## Step 3 — Upload the sample to your Roihu home staging area

Use the normal file-transfer workflow and place the downloaded ZIP in:

    /users/harism/

On Roihu, list the files and identify the exact filename:

    ls -lh /users/harism/

## Step 4 — Create a separate AVIOGNOST data workspace

Keep the existing OpenAeroOps code, environment and results untouched. On Roihu:

    mkdir -p /scratch/project_2023075/aviognost/incoming
    mkdir -p /scratch/project_2023075/aviognost/data/raw/adrr/sample
    mkdir -p /scratch/project_2023075/aviognost/data/silver
    mkdir -p /scratch/project_2023075/aviognost/data/gold
    mkdir -p /scratch/project_2023075/aviognost/manifests
    mkdir -p /scratch/project_2023075/aviognost/logs
    mkdir -p /scratch/project_2023075/aviognost/models
    mkdir -p /scratch/project_2023075/aviognost/results

## Step 5 — Copy and verify the archive

Replace the example filename with the exact file shown by ls:

    ARCHIVE="/users/harism/REPLACE_WITH_EXACT_FILENAME.zip"
    cp -n "$ARCHIVE" /scratch/project_2023075/aviognost/incoming/
    ZIP="/scratch/project_2023075/aviognost/incoming/$(basename "$ARCHIVE")"

    ls -lh "$ZIP"
    sha256sum "$ZIP" | tee /scratch/project_2023075/aviognost/manifests/adrr_sample_sha256.txt
    unzip -t "$ZIP"
    unzip -l "$ZIP" | head -80

If unzip -t reports an error, stop and re-transfer the archive. Do not delete the original upload.

## Step 6 — Extract only the sample

    unzip -q "$ZIP" -d /scratch/project_2023075/aviognost/data/raw/adrr/sample/
    find /scratch/project_2023075/aviognost/data/raw/adrr/sample -maxdepth 4 -type f | sort | head -100
    du -sh /scratch/project_2023075/aviognost/data/raw/adrr/sample

Inspect file formats, headers, date ranges and identifiers. Do not concatenate files or design final tables until the actual schema is understood. Preserve source files unchanged.

## Step 7 — First audit (after the sample is available)

The first audit will report:
1. files and formats;
2. row counts and byte sizes;
3. field names and types;
4. minimum/maximum timestamps and timezone conventions;
5. unique flight-key coverage;
6. duplicate and missing-key rates;
7. planned versus actual trajectory coverage;
8. trajectory points per flight and sampling intervals;
9. aircraft/airport/airspace identifier coverage;
10. storage estimate for the selected date range and full authorised archive.

We will write the parser against the actual sample, then test it on a second sample before any full acquisition.

## Step 8 — Check Allas before backup

Roihu scratch is temporary working storage; it is not a backup. First check the existing Allas configuration and project buckets:

    module load allas
    check-allas-connections
    rclone lsd s3allas-project_2023075:

If the project-specific endpoint is not configured, use allas-conf project_2023075 and follow the authentication prompts, then repeat the connection check. Be aware that configuring the default s3allas: endpoint can change which project it targets; prefer the project-specific endpoint when available.

Before uploading, confirm the destination bucket, quota, source terms and backup policy. Use the existing approved private research bucket if it is still available. Do not invent a bucket name or make the data public.

## Step 9 — Stop and report

After Steps 1–7, share:
- the exact sample filename and size;
- the output of unzip -l;
- the extracted file listing;
- the total extracted size;
- any access/terms restrictions shown by ADRR.

Do not start a full archive download, multi-GPU training or public dataset release until the sample audit and storage estimate are reviewed.

## Important data-handling rules

- Do not publish ADRR raw data or substantial derived records.
- Do not commit access tokens, credentials or private data paths containing secrets.
- Keep source-native files and checksums.
- Do not infer missing delays, timestamps or aircraft rotations.
- Preserve uncertainty and missingness as explicit quality fields.
