# Final report — R&D <-> BD questions, Change requirement (2026-11-17)

## Built
- Migration c4f1a7d9e2b3: table crm_rnd_request_queries (backfilled from old ask-details audit rows);
  revision change_reason / change_note / corrected_at / corrected_by_id.
- R&D question pauses R&D's clock (waiting_on = 'bd', never overdue); BD "Reply to R&D"
  (answer, channel, files, new due date) on the same request; R&D can record BD's off-portal answer
  with its final response (still late if the request was already overdue when the question was asked).
- Inquiry Customer Requirement locked after a send (PATCH + bulk import); "Change requirement":
  new revision with reason + due date, or typo correction while the revision is still Submitted.
- Every re-send asks why (inside the Send dialog); R&D sees "New revision" / "With BD" pills,
  new-revision banner with reason and before/after, Q&A thread.
- Notifications rnd_query_answered, rnd_requirement_corrected (bell + Teams).

## Review
- security: no Critical/High; Mediums fixed (bulk import bypass, lateness loophole, Edit tick).
- reviewer: High (Edit tick on Change requirement) fixed; M1/M2/L2/L4/L5 fixed.
- Open/accepted: Reply-to-R&D is gated by Send-to-R&D + view scope (as the existing send);
  tender requirement is not locked (no text field); BD reminder deferred.

## Not verified
- No live browser check (owner not signed in). Real email/Teams/SharePoint delivery mocked in tests.
