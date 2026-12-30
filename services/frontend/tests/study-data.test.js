import { describe, expect, it } from 'vitest';
import { chartData } from '../src/study-data.js';
describe('chartData', () => {
  it('converts study minutes to pie slices', () => {
    expect(chartData([{ title: 'Maths', total_minutes: 90 }, { title: 'Réseaux', total_minutes: 30 }]))
      .toEqual([{ name: 'Maths', y: 90 }, { name: 'Réseaux', y: 30 }]);
  });
  it('omits courses without sessions', () => {
    expect(chartData([{ title: 'Vide', total_minutes: 0 }])).toEqual([]);
  });
  it('handles an empty list', () => expect(chartData([])).toEqual([]));
});
