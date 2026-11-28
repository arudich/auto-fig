import itertools
import unittest

import numpy as np

from diffusion_view import simulate
from successor_view import ownership_change


class NetworkOperationsTests(unittest.TestCase):
    def test_every_changed_position_matches_clockwise_lookup(self):
        for size in range(2, 11):
            for nodes in itertools.combinations(range(size), min(3, size-1)):
                for pos in range(size):
                    leave = pos in nodes
                    if leave and len(nodes) == 1:
                        continue
                    after = set(nodes)-{pos} if leave else set(nodes)|{pos}
                    d = ownership_change(dict(size=size, nodes=list(nodes), **{'leave' if leave else 'join':pos}))
                    changed = {(d['start']+offset)%size for offset in range(1,d['count']+1)}
                    def lookup(key, active):
                        return min(active, key=lambda x:(x-key)%size)
                    actual = {key for key in range(size) if lookup(key,nodes)!=lookup(key,after)}
                    self.assertEqual(changed, actual)
                    self.assertEqual({old!=new for _,old,new in d['rows']},{False,True})

    def test_simultaneous_conservative_exchange_matches_iteration(self):
        names, initial, weights, dt, first, ticks, states = simulate(dict(
            initial={'A':0,'B':100,'C':0},edges=[['A','B',.4],['B','C',.1]]))
        np.testing.assert_allclose(first,[40,50,10])
        expected = initial.copy()
        for t in range(ticks[-1]+1):
            if t in ticks:
                np.testing.assert_allclose(states[ticks==t][0],expected,atol=1e-10)
            expected += dt*(weights@expected-weights.sum(axis=1)*expected)
        np.testing.assert_allclose(states.sum(axis=1),100)
        with self.assertRaises(ValueError):
            simulate(dict(initial={'A':0,'B':100},edges=[['A','B',.6]],dt=2))

    def test_extreme_bottleneck_and_nonsettling_periodic_exchange(self):
        periodic = dict(initial={'A':1,'B':0},edges=[['A','B',1]])
        *_,ticks,states = simulate(periodic)
        np.testing.assert_allclose(states[:,0],1-ticks%2,atol=1e-12)

    def test_pulse_has_both_contrasts_without_overwriting_supplied_data(self):
        from diffusion_view import weak_bridge_groups, contrasts
        spec=dict(edges=[['A','B',.4],['C','D',.4],['B','C',.02]],pulse=['A',10])
        names, initial, weights, dt, first, ticks, history = simulate(spec)
        groups=weak_bridge_groups(weights,names)
        self.assertEqual(groups,[['A','B'],['C','D']])
        within,across,t=contrasts(groups,names,history)
        self.assertGreater(across[t],.5*across[0])
        self.assertLessEqual(within[t],.1*within[0])
        with self.assertRaises(ValueError):
            simulate(dict(spec,initial={'A':1,'B':0,'C':1,'D':0}))

    def test_delayed_response_and_non_unit_step_in_the_rendered_figure(self):
        from xml.etree import ElementTree
        from figures import render
        spec = dict(kind='diffusion',focus='R',initial={'L':60,'M':0,'R':0},
                    edges=[['L','M',.4],['M','R',.4]],dt=.5,unit='s')
        root=ElementTree.fromstring(render(spec))
        labels=[e.text for e in root.iter() if e.tag.endswith('}text')]
        for value in ['After One Update','M → R    12 × 0.4 × 0.5 = 2.4','0 s','0.5 s','1 s','2.4']:
            self.assertIn(value,labels)

    def test_specialized_routes_preserve_other_rules_and_followups(self):
        import json
        from harness import input_context
        for prompt in ('Explain heat advection in a directed network.',
                       'A node joins a counter-clockwise hash ring.'):
            self.assertNotIn('drawing_contract',json.loads(input_context([],[],prompt)))
        self.assertNotIn('drawing_contract',json.loads(input_context([], [{'id':'old'}],
                                                                   'Explain heat diffusion on a graph')))

    def test_cycle_respects_clockwise_node_order(self):
        from diffusion_view import _layout
        edges=np.array([[0,1,0,1],[1,0,1,0],[0,1,0,1],[1,0,1,0]])
        a,b,c,d=_layout(edges)
        self.assertGreater(a[1],c[1])
        self.assertGreater(b[0],d[0])

    def test_full_compression_and_halving_preserve_the_root_and_side_branch(self):
        from parent_walk import compress
        parents=dict(E='D',D='C',C='B',B='A',A='R',R='R',X='C')
        chain, after, following = compress(dict(parents=parents,find='E'))
        self.assertEqual(chain,list('EDCBAR'))
        self.assertEqual(following,['E','R'])
        self.assertTrue(all(after[n]=='R' for n in chain))
        self.assertEqual(after['X'],'C')
        _, half, following=compress(dict(parents=parents,find='E',mode='halve'))
        self.assertEqual(following,list('ECAR'))
        self.assertEqual({n for n in parents if half[n]!=parents[n]},set('EC'))
        with self.assertRaises(ValueError):
            compress(dict(parents={'X':'Y','Y':'X'},find='X'))

    def test_title_treatment_preserves_variables_and_units(self):
        from figures import figure_title_case
        self.assertEqual(figure_title_case('heat transfer in 10 ms for x and Δt'),
                         'Heat Transfer in 10 ms for x and Δt')

    def test_uniform_rate_control_preserves_rates_and_reveals_structural_bridge(self):
        from diffusion_view import contrasts, weak_bridge_groups
        links = [['A','B'],['A','C'],['B','C'],['C','D'],['D','E'],['D','F'],['E','F']]
        spec = dict(rate=.3,edges=links,pulse=['A',10])
        names,_,w,_,_,t,states = simulate(spec)
        groups = weak_bridge_groups(w,names)
        self.assertEqual(groups,[['A','B','C'],['D','E','F']])
        inside,between,k = contrasts(groups,names,states)
        self.assertEqual(t[k],1)
        self.assertAlmostEqual(inside[k],1)
        self.assertEqual(t[np.flatnonzero(between<=between[0]/2)[0]],6)
        with self.assertRaisesRegex(ValueError,'conflicts with the shared rate'):
            simulate(dict(spec,edges=links[:-1]+[['E','F',.01]]))
        # A uniform path does not justify inventing two clusters.
        names,_,w,*_ = simulate(dict(spec,edges=[['A','B'],['B','C'],['C','D']]))
        self.assertIsNone(weak_bridge_groups(w,names))
