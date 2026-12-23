-- Security migration: Lock down anon INSERT/UPDATE on brands, brand_dna, client_briefs
-- Project: rgxpoeslvulyhrpztfwv
-- Admin UID verified in auth.users: 08deb088-84d6-4b5e-90a7-2b5182bda4a6
-- Keeps existing anon SELECT policies intact so read-only dashboard view works before login.
-- Does NOT grant DELETE to authenticated.

-- 1. public.brands
DROP POLICY IF EXISTS "Allow anon INSERT" ON public.brands;
DROP POLICY IF EXISTS "Allow anon UPDATE" ON public.brands;
DROP POLICY IF EXISTS "Allow anon mark watchlist done" ON public.brands;
REVOKE INSERT, UPDATE ON public.brands FROM anon;
GRANT SELECT, INSERT, UPDATE ON public.brands TO authenticated;

DROP POLICY IF EXISTS "Founder INSERT brands" ON public.brands;
CREATE POLICY "Founder INSERT brands"
  ON public.brands
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);

DROP POLICY IF EXISTS "Founder UPDATE brands" ON public.brands;
CREATE POLICY "Founder UPDATE brands"
  ON public.brands
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid)
  WITH CHECK (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);

-- 2. public.brand_dna
DROP POLICY IF EXISTS "Allow anon INSERT" ON public.brand_dna;
DROP POLICY IF EXISTS "Allow anon UPDATE" ON public.brand_dna;
REVOKE INSERT, UPDATE ON public.brand_dna FROM anon;
GRANT SELECT, INSERT, UPDATE ON public.brand_dna TO authenticated;

DROP POLICY IF EXISTS "Founder INSERT brand_dna" ON public.brand_dna;
CREATE POLICY "Founder INSERT brand_dna"
  ON public.brand_dna
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);

DROP POLICY IF EXISTS "Founder UPDATE brand_dna" ON public.brand_dna;
CREATE POLICY "Founder UPDATE brand_dna"
  ON public.brand_dna
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid)
  WITH CHECK (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);

-- 3. public.client_briefs
DROP POLICY IF EXISTS "Allow anon INSERT client_briefs" ON public.client_briefs;
DROP POLICY IF EXISTS "Allow anon UPDATE client_briefs" ON public.client_briefs;
REVOKE INSERT, UPDATE ON public.client_briefs FROM anon;
GRANT SELECT, INSERT, UPDATE ON public.client_briefs TO authenticated;

DROP POLICY IF EXISTS "Founder SELECT client_briefs" ON public.client_briefs;
CREATE POLICY "Founder SELECT client_briefs"
  ON public.client_briefs
  FOR SELECT
  TO authenticated
  USING (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);

DROP POLICY IF EXISTS "Founder INSERT client_briefs" ON public.client_briefs;
CREATE POLICY "Founder INSERT client_briefs"
  ON public.client_briefs
  FOR INSERT
  TO authenticated
  WITH CHECK (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);

DROP POLICY IF EXISTS "Founder UPDATE client_briefs" ON public.client_briefs;
CREATE POLICY "Founder UPDATE client_briefs"
  ON public.client_briefs
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid)
  WITH CHECK (auth.uid() = '08deb088-84d6-4b5e-90a7-2b5182bda4a6'::uuid);
