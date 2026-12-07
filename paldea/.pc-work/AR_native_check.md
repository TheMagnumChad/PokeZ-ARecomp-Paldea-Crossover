# AR native box icon check

Run `ar-ico-01` in a Claude-lead gap. Use a reviewed W12 native capture run with a caught normal Lechonk (915/0) in the party or the displayed box. An eligible W12 port in the same position also works. The seed needs a successful receipt and a saved outdoor Continue state with Boxes accessible. The current stock catch seed is only the source of the menu input timing.

From the project root, substitute the reviewed private QA label for `W12-CAPTURE-LABEL`. `--spec` prepares the ordinary lead wrapper input without launching the game.

```powershell
$py = 'C:/Users/sjbel/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$spec = 'D:/Games/Paldea/tools/ar-pillow/AR_native_slot_spec.json'
$seed = 'W12-CAPTURE-LABEL'
$slotSpec = & $py -I -B .pc-work/AR_icon_check.py --spec $seed
if ($LASTEXITCODE -ne 0) { throw 'AR spec preflight failed' }
$slotSpec | Set-Content -LiteralPath $spec -Encoding utf8
& $py -B .pc-work/claude_lead_slot.py $spec
```

- Mount W12 in the new QA directory, then apply AR icons to that mount. The runner copies the seed and uses the existing hidden, muted, internal-input harness.
- Replay A at f900 (Continue), X at f2890 (menu) and A at f3190 (Boxes). Capture f2550, f2840, f3060, f3380, f3640 and f3860. Stop at f3900. The six captures use the stock Boxes route timing.
- Pass when the displayed party or box includes the reviewed species and its portrait matches the staged artwork. For Lechonk, compare `pm1019_00_00_00_0.bntx` against the image for Violet's `pm1019_00_00_00_big.bntx`. Check that nearby stock icons still render and that the receipt has six frames and exit 0. Record the exact icon path if the read trace exposes it. An absent species or a different menu makes the check inconclusive.

For a separate W12 QA folder, run `AR_apply_icons.py --data D:/Games/Paldea/pc-agent-20261114/private/unified-za-qa/<label>/data` after mounting W12 and before boot. Add `--include-forms` after the seven form rows and models are mounted. The apply preflight checks the staged hashes and the mounted catalogue before it writes an icon.
