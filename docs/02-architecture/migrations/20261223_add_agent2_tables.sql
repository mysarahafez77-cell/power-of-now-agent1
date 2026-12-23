-- Additive migration: Agent 2 runs & deliverables isolated behind Founder-only RLS
-- Project: rgxpoeslvulyhrpztfwv
-- Admin UID verified in auth.users: 08deb088-84d6-4b5e-90a7-2b5182bda4a6
-- Does NOT modify or drop any of the 9 existing Agent 1 tables.

CREATE TABLE IF NOT EXISTS public.agent2_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  brand_id uuid NOT NULL REFERENCES public.brands(id) ON DELETE CASCADE,
  run_slug text NOT NULL,
  run_type text NOT NULL DEFAULT 'stage02_pitch',
  agent_version text NOT NULL DEFAULT 'v2.0.0',
  entry_wedge text NOT NULL DEFAULT 'Marketing & Social Media Management',
  skills_invoked text[] NOT NULL DEFAULT '{}',
  status text NOT NULL DEFAULT 'draft_for_human_approval'
    CHECK (status IN ('draft_for_human_approval', 'approved', 'sent', 'archived')),
  source_file text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (brand_id, run_slug)
);

CREATE TABLE IF NOT EXISTS public.agent2_deliverables (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id uuid NOT NULL REFERENCES public.agent2_runs(id) ON DELETE CASCADE,
  brand_id uuid NOT NULL REFERENCES public.brands(id) ON DELETE CASCADE,
  section_order int NOT NULL,
  deliverable_type text NOT NULL,
  title text NOT NULL,
  visibility text NOT NULL DEFAULT 'internal_only'
    CHECK (visibility IN ('internal_only', 'client_shareable')),
  approval_status text NOT NULL DEFAULT 'draft_for_human_approval'
    CHECK (approval_status IN ('draft_for_human_approval', 'approved', 'sent', 'archived')),
  content_md text NOT NULL,
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (run_id, section_order)
);

CREATE INDEX IF NOT EXISTS idx_agent2_runs_brand_id ON public.agent2_runs (brand_id);
CREATE INDEX IF NOT EXISTS idx_agent2_deliverables_run_id ON public.agent2_deliverables (run_id);
CREATE INDEX IF NOT EXISTS idx_agent2_deliverables_brand_id ON public.agent2_deliverables (brand_id);

CREATE OR REPLACE FUNCTION public.set_agent2_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_agent2_runs_updated_at ON public.agent2_runs;
CREATE TRIGGER trg_agent2_runs_updated_at
  BEFORE UPDATE ON public.agent2_runs
  FOR EACH ROW
  EXECUTE FUNCTION public.set_agent2_updated_at();

DROP TRIGGER IF EXISTS trg_agent2_deliverables_updated_at ON public.agent2_deliverables;
CREATE TRIGGER trg_agent2_deliverables_updated_at
  BEFORE UPDATE ON public.agent2_deliverables
  FOR EACH ROW
  EXECUTE FUNCTION public.set_agent2_updated_at();

ALTER TABLE public.agent2_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent2_deliverables ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.agent2_runs FROM anon;
REVOKE ALL ON public.agent2_deliverables FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.agent2_runs TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.agent2_deliverables TO authenticated;
GRANT ALL ON public.agent2_runs TO service_role;
GRANT ALL ON public.agent2_deliverables TO service_role;

DROP POLICY IF EXISTS "Founder full access agent2_runs" ON public.agent2_runs;
CREATE POLICY "Founder full access agent2_runs"
  ON public.agent2_runs
  FOR ALL
  TO authenticated
  USING (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid)
  WITH CHECK (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);

DROP POLICY IF EXISTS "Founder full access agent2_deliverables" ON public.agent2_deliverables;
CREATE POLICY "Founder full access agent2_deliverables"
  ON public.agent2_deliverables
  FOR ALL
  TO authenticated
  USING (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid)
  WITH CHECK (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);
