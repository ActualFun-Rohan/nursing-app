import { describe, it, expect } from 'vitest';
import { formatFileSize, formatDate, getStatusColor, cn } from '@/lib/utils';

describe('utils', () => {
  describe('formatFileSize', () => {
    it('formats bytes correctly', () => {
      expect(formatFileSize(0)).toBe('0 Bytes');
      expect(formatFileSize(1024)).toBe('1 KB');
      expect(formatFileSize(1024 * 1024)).toBe('1 MB');
      expect(formatFileSize(1024 * 1024 * 1024)).toBe('1 GB');
      expect(formatFileSize(1536)).toBe('1.5 KB');
    });
  });

  describe('formatDate', () => {
    it('formats date correctly', () => {
      const date = new Date('2024-01-15T10:30:00Z');
      const formatted = formatDate(date);
      expect(formatted).toContain('Jan');
      expect(formatted).toContain('15');
      expect(formatted).toContain('2024');
    });
  });

  describe('getStatusColor', () => {
    it('returns correct color classes for each status', () => {
      expect(getStatusColor('ready')).toContain('green');
      expect(getStatusColor('processing')).toContain('blue');
      expect(getStatusColor('queued')).toContain('blue');
      expect(getStatusColor('outline_ready')).toContain('yellow');
      expect(getStatusColor('failed')).toContain('red');
      expect(getStatusColor('unknown')).toContain('gray');
    });
  });

  describe('cn', () => {
    it('merges class names correctly', () => {
      expect(cn('a', 'b')).toBe('a b');
      expect(cn('a', false && 'b')).toBe('a');
      expect(cn('p-2', 'p-4')).toBe('p-4'); // tailwind-merge should handle conflicts
    });
  });
});