# Root causes

1. Player seek previously assigned currentTime while Mark Start/End would still emit cached presentationTime; the server converted that timestamp with floor/clamp navigation logic.
2. The negative draft queue required VERIFIED_NEGATIVE, a technical candidate, and a matching pin. Reviews with hazard or uncertainty decisions could disappear. The active editor was also tied to the queue dropdown, so a filter change could hide it.
3. Synchronous source-frame display repeated decoding on reruns, including the redraw after player marks. A proxy still preparing returned before rendering the editor. The exact cause of the reported production freeze is unverified.
4. Pending frame marks existed in memory until Add Event. V5.1 stopped saving/submitting pending marks. V6.1 adds a navigation guard and rejects duplicate event signatures before altering the interval list.
5. Hard-coded global dark CSS overrode Streamlit controls and theme. Theme defaults now style the main page, and the frame controls use theme-aware local colors.

## Mixed UI/backend runtime

The current .venv interpreter imports ReviewRepository from ground_truth_studio/review_repository.py in this worktree, where own_saved_drafts(self, token, kind) exists. An older loaded class still lacks the method even when new UI source calls it. Edge reproduced this combination using the actual pre-V6.1 repository module. The app now checks its loaded repository before opening an editor and provides explicit process restart instructions. The exact state of the reporter's original process was not inspected.
