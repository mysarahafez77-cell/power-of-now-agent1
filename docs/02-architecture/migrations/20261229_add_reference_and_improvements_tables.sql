-- Additive migration: Reference Dashboard items & Agent Improvements DB (T29-v2 / D24)
-- Project: rgxpoeslvulyhrpztfwv
-- Admin UID verified in auth.users: 08deb088-84d6-4b5e-90a7-2b5182bda4a6
-- Does NOT modify or drop any existing Agent 1 or Agent 2 tables.

CREATE OR REPLACE FUNCTION public.set_reference_hub_updated_at()
RETURNS trigger
LANGUAGE plpgsql
SET search_path = ''
AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

CREATE TABLE IF NOT EXISTS public.reference_items (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_tag text NOT NULL DEFAULT 'PON',
  source_type text NOT NULL
    CHECK (source_type IN ('github_repo', 'apify_concept', 'skill_file', 'doc_or_article')),
  source_url text NOT NULL,
  title text NOT NULL,
  category text NOT NULL,
  summary_ar text NOT NULL DEFAULT '',
  extracted_notes text NOT NULL DEFAULT '',
  rating smallint
    CHECK (rating IS NULL OR (rating >= 1 AND rating <= 5)),
  status text NOT NULL DEFAULT 'new'
    CHECK (status IN ('new', 'reviewed', 'promoted', 'archived')),
  is_apify_gated boolean NOT NULL DEFAULT false,
  apify_gate_status text NOT NULL DEFAULT 'not_applicable'
    CHECK (apify_gate_status IN ('not_applicable', 'pending', 'accepted', 'rejected')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (project_tag, source_url)
);

CREATE TABLE IF NOT EXISTS public.agent_improvements (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  agent_id text NOT NULL
    CHECK (agent_id IN ('agent_1', 'agent_2')),
  tracker_code text NOT NULL,
  reference_id uuid REFERENCES public.reference_items(id) ON DELETE SET NULL,
  target_pillar text NOT NULL
    CHECK (target_pillar IN ('agent', 'workflow', 'skill', 'scraper_input')),
  target_skill_name text NOT NULL DEFAULT '',
  team_tag text NOT NULL DEFAULT 'team_b_challenger'
    CHECK (team_tag IN ('team_a_baseline', 'team_b_challenger')),
  linked_gap_id text,
  apify_gate_answer text,
  apify_gate_status text NOT NULL DEFAULT 'not_applicable'
    CHECK (apify_gate_status IN ('not_applicable', 'pending', 'accepted', 'rejected')),
  apify_gate_reason text,
  before_evidence text,
  after_evidence text,
  promotion_status text NOT NULL DEFAULT 'proposed'
    CHECK (promotion_status IN ('proposed', 'testing_team_b', 'promoted_to_team_a', 'rejected')),
  founder_approved boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (agent_id, tracker_code),
  CONSTRAINT chk_agent_improvements_promotion_gate
    CHECK (
      promotion_status <> 'promoted_to_team_a'
      OR (founder_approved = true AND apify_gate_status NOT IN ('pending', 'rejected'))
    )
);

CREATE INDEX IF NOT EXISTS idx_reference_items_project_tag
  ON public.reference_items (project_tag, status);

CREATE INDEX IF NOT EXISTS idx_reference_items_category
  ON public.reference_items (category);

CREATE INDEX IF NOT EXISTS idx_agent_improvements_agent_team
  ON public.agent_improvements (agent_id, team_tag, promotion_status);

CREATE INDEX IF NOT EXISTS idx_agent_improvements_reference_id
  ON public.agent_improvements (reference_id);

DROP TRIGGER IF EXISTS trg_reference_items_updated_at ON public.reference_items;
CREATE TRIGGER trg_reference_items_updated_at
  BEFORE UPDATE ON public.reference_items
  FOR EACH ROW
  EXECUTE FUNCTION public.set_reference_hub_updated_at();

DROP TRIGGER IF EXISTS trg_agent_improvements_updated_at ON public.agent_improvements;
CREATE TRIGGER trg_agent_improvements_updated_at
  BEFORE UPDATE ON public.agent_improvements
  FOR EACH ROW
  EXECUTE FUNCTION public.set_reference_hub_updated_at();

ALTER TABLE public.reference_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.agent_improvements ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.reference_items FROM anon;
REVOKE ALL ON public.agent_improvements FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.reference_items TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.agent_improvements TO authenticated;
GRANT ALL ON public.reference_items TO service_role;
GRANT ALL ON public.agent_improvements TO service_role;

DROP POLICY IF EXISTS "Founder full access reference_items" ON public.reference_items;
CREATE POLICY "Founder full access reference_items"
  ON public.reference_items
  FOR ALL
  TO authenticated
  USING ((SELECT auth.uid()) = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid)
  WITH CHECK ((SELECT auth.uid()) = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);

DROP POLICY IF EXISTS "Founder full access agent_improvements" ON public.agent_improvements;
CREATE POLICY "Founder full access agent_improvements"
  ON public.agent_improvements
  FOR ALL
  TO authenticated
  USING ((SELECT auth.uid()) = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid)
  WITH CHECK ((SELECT auth.uid()) = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);
