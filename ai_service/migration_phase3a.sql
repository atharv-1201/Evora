-- ==========================================
-- PHASE 3A MIGRATION SCRIPT
-- Purpose: Executive Budget Tracking & Secure Certificate Storage
-- ==========================================

-- 1. ADD THE NEGOTIATED BUDGET COLUMN
-- This stores the final amount approved by the College Admin (Campus Life Director)
ALTER TABLE public.event_budgets 
ADD COLUMN IF NOT EXISTS approved_budget_total numeric DEFAULT 0;

-- 2. (Skipped) ENABLE ROW-LEVEL SECURITY ON STORAGE
-- Supabase enforces RLS on storage.objects by default, so we don't need to manually alter it.

-- 3. SECURE THE CERTIFICATES DIRECTORY
-- This policy ensures that only users with the role of 'HOD' or 'COORDINATOR' 
-- in our profiles table can download PDFs located in the 'certificates/' folder.
CREATE POLICY "Certificates Viewable by HOD and Coordinator Only"
ON storage.objects FOR SELECT
USING (
  bucket_id = 'event_files'
  AND auth.role() = 'authenticated'
  AND name ILIKE 'certificates/%'
  AND (
    EXISTS (
      SELECT 1 FROM public.profiles
      WHERE profiles.id = auth.uid()
      AND profiles.role IN ('HOD', 'COORDINATOR')
    )
  )
);
