'use client';

import { SessionProvider } from '@supabase/auth-helpers-react';
import { SupabaseProvider } from '@/lib/supabase-provider';
import { ThemeProvider } from '@/components/theme-provider';
import type { Session } from '@supabase/supabase-js';

export function Providers({ children, initialSession }: { children: React.ReactNode; initialSession: Session | null }) {
  return (
    <SessionProvider initialSession={initialSession}>
      <SupabaseProvider>
        <ThemeProvider
          attribute="class"
          defaultTheme="dark"
          enableSystem
          disableTransitionOnChange
        >
          {children}
        </ThemeProvider>
      </SupabaseProvider>
    </SessionProvider>
  );
}