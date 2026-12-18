# Draft access and recovery

The draft dashboard queries current owned heads independent of semantic class or candidate membership. The exact current session ID is loaded through the ownership check. A revision-0 draft can appear with an explanation that Save Draft has not been recorded. Historical superseded heads remain in SQLite.

Final read-only owner query: 4 current drafts. With save receipt: VN_NEG_45, VN_NEG_49. Started without receipt: VN_NEG_20, VN_NEG_46. Historical target already submitted: VN_NEG_43, VN_NEG_47, VN_NEG_50, VN_NEG_51. VN_NEG_46 also has a retained submitted Revision 2; the active head is a new empty independent Round B Revision 0. See REVIEW_PRESERVATION_RECEIPT.json for the owner-attributed transactions and audit timestamps. See DRAFT_ACCESS_STATUS.csv. The lookup ran against a private snapshot and UI resume was checked using isolated fixture accounts. T06?T11 cover multi-interval save, refresh/restart, authenticated ownership and removal from the draft list after submit. T12?T15 cover a rolled-back audit write, pending marks, duplicate intervals and submitted-record immutability. T17 uses concurrent/stale-writer cases in the existing annotation and UI suites.

Review-page navigation and logout guard unsaved inputs. A browser refresh or closing the tab can end the Streamlit session. Use Save Draft before either operation.
