# Commands and exit codes

Run commands from the repository root. Environment settings and exact arguments are in each command file.
Exit 0 on the Gate and catalog validators records completion of the audit command. Scientific admission remains BLOCKED.
The broad Windows runs used the same marker expression. Failing OS-level scenarios remain enabled.

| Command record | Process exit or recorded disposition | Log |
|---|---|---|
| [actions_reference](raw/actions_reference.command.txt) | [0](raw/actions_reference.exit.txt) | (no console log) |
| [benchmark](raw/benchmark.command.txt) | [0](raw/benchmark.exit.txt) | [log](raw/benchmark.log) |
| [broad](raw/broad.command.txt) | [1](raw/broad.exit.txt) | [log](raw/broad.log) |
| [broad_windows](raw/broad_windows.command.txt) | [1](raw/broad_windows.exit.txt) | [log](raw/broad_windows.log) |
| [broad_windows_final](raw/broad_windows_final.command.txt) | [1](raw/broad_windows_final.exit.txt) | [log](raw/broad_windows_final.log) |
| [catalog](raw/catalog.command.txt) | [0](raw/catalog.exit.txt) | [log](raw/catalog.log) |
| [catalog_provenance](raw/catalog_provenance.command.txt) | [0](raw/catalog_provenance.exit.txt) | [log](raw/catalog_provenance.log) |
| [catalog_reconciliation](raw/catalog_reconciliation.command.txt) | [0](raw/catalog_reconciliation.exit.txt) | [log](raw/catalog_reconciliation.log) |
| [evidence_reconciliation](raw/evidence_reconciliation.command.txt) | [0](raw/evidence_reconciliation.exit.txt) | [log](raw/evidence_reconciliation.log) |
| [export](raw/export.command.txt) | [0](raw/export.exit.txt) | [log](raw/export.log) |
| [gate](raw/gate.command.txt) | [0](raw/gate.exit.txt) | [log](raw/gate.log) |
| [git_preflight](raw/git_preflight.command.txt) | [0](raw/git_preflight.exit.txt) | [log](raw/git_preflight.log) |
| [gpu_environment](raw/gpu_environment.command.txt) | [python=0; nvidia-smi=0](raw/gpu_environment.exit.txt) | [log](raw/gpu_environment.log) |
| [mt2_cli_dry](raw/mt2_cli_dry.command.txt) | [0](raw/mt2_cli_dry.exit.txt) | [log](raw/mt2_cli_dry.log) |
| [mt2_inventory](raw/mt2_inventory.command.txt) | [0](raw/mt2_inventory.exit.txt) | [log](raw/mt2_inventory.log) |
| [mt4_inventory](raw/mt4_inventory.command.txt) | [0](raw/mt4_inventory.exit.txt) | [log](raw/mt4_inventory.log) |
| [ort_cuda_cpu_rejection](raw/ort_cuda_cpu_rejection.command.txt) | [python=1; receipt_written=False](raw/ort_cuda_cpu_rejection.exit.txt) | [log](raw/ort_cuda_cpu_rejection.log) |
| [ort_cuda_direct_download](raw/ort_cuda_direct_download.command.txt) | [NOT_RUN_USER_DENIED](raw/ort_cuda_direct_download.exit.txt) | (no console log) |
| [ort_cuda_install](raw/ort_cuda_install.command.txt) | [1](raw/ort_cuda_install.exit.txt) | [log](raw/ort_cuda_install.log) |
| [ort_cuda_install_1202](raw/ort_cuda_install_1202.command.txt) | [session_exit=1; termination=cancelled_after_stalled_wheel_download; wheel_bytes_observed=0](raw/ort_cuda_install_1202.exit.txt) | [log](raw/ort_cuda_install_1202.log) |
| [ort_cuda_install_retry](raw/ort_cuda_install_retry.command.txt) | [1](raw/ort_cuda_install_retry.exit.txt) | [log](raw/ort_cuda_install_retry.log) |
| [ort_cuda_parity](raw/ort_cuda_parity.command.txt) | [NOT_RUN](raw/ort_cuda_parity.exit.txt) | [log](raw/ort_cuda_parity.log) |
| [ort_cuda_wheel_probe](raw/ort_cuda_wheel_probe.command.txt) | [metadata_request=0; wrapper_exit=1; curl_native_exit=not_captured](raw/ort_cuda_wheel_probe.exit.txt) | [log](raw/ort_cuda_wheel_probe.log) |
| [package_scope](raw/package_scope.command.txt) | [0](raw/package_scope.exit.txt) | [log](raw/package_scope.log) |
| [physical_lineage](raw/physical_lineage.command.txt) | [0](raw/physical_lineage.exit.txt) | [log](raw/physical_lineage.log) |
| [posix_probe](raw/posix_probe.command.txt) | [1](raw/posix_probe.exit.txt) | [log](raw/posix_probe.log) |
| [protected_inputs](raw/protected_inputs.command.txt) | [git_diff=0; m0_matches=True](raw/protected_inputs.exit.txt) | [log](raw/protected_inputs.log) |
| [rtsp](raw/rtsp.command.txt) | [0](raw/rtsp.exit.txt) | [log](raw/rtsp.log) |
| [targeted](raw/targeted.command.txt) | [0](raw/targeted.exit.txt) | [log](raw/targeted.log) |
| [targeted_final](raw/targeted_final.command.txt) | [0](raw/targeted_final.exit.txt) | [log](raw/targeted_final.log) |
| [teardown_probe](raw/teardown_probe.command.txt) | [1](raw/teardown_probe.exit.txt) | [log](raw/teardown_probe.log) |
| [teardown_windows](raw/teardown_windows.command.txt) | [0](raw/teardown_windows.exit.txt) | [log](raw/teardown_windows.log) |
| [timeline_probe](raw/timeline_probe.command.txt) | [datasets/negative_videos/VN_POS_07.mp4=0; datasets/negative_videos/VN_POS_08.mp4=0; datasets/negative_videos/VN_NEG_48.mp4=0](raw/timeline_probe.exit.txt) | (no console log) |
| [validation_gate](raw/validation_gate.command.txt) | [1](raw/validation_gate.exit.txt) | [log](raw/validation_gate.log) |

The initial sandboxed Git fetch returned 1 on the protected FETCH_HEAD write. The authorized fetch returned 0 and all three refs matched.
The GitHub API result is the selected output of the successful authorized read-only request.
The direct GPU wheel request was declined before a process was launched.
The earlier catalog packet-rank scan is preserved. The reconciliation keeps the 14 pre-existing holds and preserves the other 24 rank deltas as diagnostics.

Run artifact_hashes.py --check to verify package bytes. Scratch model binaries and dependency files are local. Their applicable artifact hashes appear in the receipts.
