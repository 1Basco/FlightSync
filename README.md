# FlightSync

> **Inspired by [FPV Sync](https://github.com/platy4/fpv-sync) by [platy4](https://github.com/platy4)**
>
> Thank you, platy4, for showing how a whole session of FPV footage can be matched and synchronized automatically. If you edit in Premiere Pro, check out [the original FPV Sync panel](https://github.com/platy4/fpv-sync#readme).

FlightSync is an independent project for DaVinci Resolve and is not affiliated with platy4.

FlightSync matches FPV flights across a batch of action camera recordings and goggle DVR or stickcam footage. It creates editable DaVinci Resolve timelines for the full session and each matched flight. Processing stays on your computer. FlightSync writes only FCPXML files and a short report, leaving the original recordings in place.

## Getting started on Windows

Choose **English** or **Português (Brasil)** in the top-right corner. FlightSync uses your system language on first launch and remembers your selection. Switching languages keeps your selected files, camera, layout and aspect ratio.

1. Download [FlightSync.exe for Windows x64](https://github.com/renanbsantos/FlightSync/releases/download/v0.3.0-beta/FlightSync.exe) from the [v0.3.0 Beta release](https://github.com/renanbsantos/FlightSync/releases/tag/v0.3.0-beta). [Verify the download](#verify-a-download) and run the executable. No Python installation is required. To run from source, follow the [development instructions](#development).
2. Select the drone’s action camera footage and the second camera’s recordings. Choose individual files (**Videos**) or one folder (**Folder**) per camera. FlightSync skips subfolders.
3. Choose **DVR** to match footage by visual similarity or **Stickcam** to match by shared audio. Select a layout, aspect ratio and output folder, then click **Create projects**.
4. In DaVinci Resolve, choose **File → Import → Timeline**. Select the session FCPXML or a single flight’s FCPXML. Keep media import and sizing information enabled. If prompted, select the resolution that matches your chosen format.

## Layouts

| Layout | Portuguese label | Result |
| --- | --- | --- |
| Picture-in-picture (default) | PiP | The action camera fills the frame with a centered crop. The second camera appears in the lower-right corner. |
| Stacked | Empilhado | Action camera on top, DVR or stickcam below. |
| Side by side | Lado a lado | Action camera on the left, second camera on the right. |
| Sync only | Só sincronizar | Two aligned tracks with no position or scale adjustments. Hide the upper track to see the lower one. |
| All layouts | Todos | One analysis generates all four layouts for the session and each flight in the selected aspect ratio. |

All timelines use 60 fps. The default is **1:1** (1080 × 1080). Other options include **9:16** (1080 × 1920), **4:5** (1080 × 1350), **16:9** (1920 × 1080) and **4:3** (1440 × 1080).

Stacked and side-by-side layouts preserve the original framing, so black bars may appear. FlightSync lowers the second camera’s audio level.

## Experimental features and limitations

- Select one secondary camera per run. DVR matching requires at least 45 seconds of similar footage. Stickcam matching requires at least 10 seconds of shared audio. Noise and clock drift can reduce accuracy.
- Keep DJI LRF files next to their MP4 originals to speed up visual matching. FlightSync joins sequentially numbered DJI chapters when their recording times are contiguous.
- Check sync at the beginning and end of each flight. Position, scale and playback speed still need verification in Resolve. See `Summary.txt` (or `Resumo.txt` in Portuguese) for unmatched files.
- Keep source recordings in place. Generated timelines contain local file paths, so exclude them from public repositories.

## Verify a download

The [Windows workflow](.github/workflows/windows.yml) runs tests, builds the executable on a GitHub-hosted runner and checks that the app starts. A separate job generates a signed build provenance attestation. To check the executable with the GitHub CLI, run the following commands from the download folder.

```powershell
gh attestation verify .\FlightSync.exe --repo renanbsantos/FlightSync --signer-workflow renanbsantos/FlightSync/.github/workflows/windows.yml
Get-FileHash .\FlightSync.exe -Algorithm SHA256
```

Compare the hash with `SHA256SUMS.txt`. The attestation identifies the build workflow and source commit. The executable does not have a Windows Authenticode signature, so SmartScreen may still show a warning.

## Development

Use 64-bit Python 3.14 with Tk on Windows. From the repository root, run these commands in a virtual environment to install dependencies, run tests and launch the app.

```powershell
python -m pip install -r requirements.txt
python -m unittest -b
python app.py
```

To build the Windows application, run the following command.

```powershell
python -m PyInstaller --windowed --onefile --collect-all av --name FlightSync app.py
```

The build outputs the application to `dist/FlightSync.exe`. FlightSync uses NumPy and PyAV. PyAV includes FFmpeg shared libraries. Review the dependency licenses before redistributing binaries.
