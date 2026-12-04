import unittest
from xml.etree import ElementTree

import re
import figures
from vector_labels import text_box


class VectorTests(unittest.TestCase):
    def test_edge_labels_turn_inward_without_moving_the_anchor_or_shrinking(self):
        panel=dict(kind='vector',height=210,program="""
            fig.text(w-12,62,'Current Forecast',19,'#112233','start');
            fig.text(12,125,'Previous Forecast',19,'#112233','end');
        """)
        root=ElementTree.fromstring(figures.render(panel))
        labels={node.text:node for node in root.findall('{*}text')}
        right,left=labels['Current Forecast'],labels['Previous Forecast']
        self.assertEqual((right.get('x'),right.get('text-anchor')),('988','end'))
        self.assertEqual((left.get('x'),left.get('text-anchor')),('12','start'))
        self.assertTrue(all(node.get('font-size')=='19' for node in (right,left)))

    def test_fixed_views_repair_a_small_label_spill_without_growing(self):
        from vector_panel import vector_layout
        figure=dict(kind='vector',height=240,fitLabels=False,views=[{'label':'A'},{'label':'B'}],
                    program="fig.text(1,40,'x',13); fig.text(2,80,'y',13); fig.text(-40,120,'far',13);")
        svg,height=vector_layout(figure)
        self.assertEqual(height,240)
        for pane in ElementTree.fromstring(svg).findall('{*}svg'):
            labels={t.text:float(t.get('x')) for t in pane.findall('{*}text')}
            self.assertGreater(labels['x'],7)
            self.assertGreater(labels['y'],7)
            self.assertEqual(labels['far'],-40)

    def test_bottom_caption_wrap_growth_keeps_matched_views_equal(self):
        from vector_panel import vector_layout
        figure=dict(kind='vector',height=220,
                    views=[{'label':'A','note':'First view.'},{'label':'B','note':
                           'Use the shared scale for every row. Give the reader room to compare both groups.'}],
                    program="fig.textBox([8,h-40,294,36],view.note,{size:15});")
        svg,height=vector_layout(figure)
        panes=ElementTree.fromstring(svg).findall('{*}svg')
        self.assertGreater(height,220)
        self.assertEqual(panes[0].get('height'),panes[1].get('height'))
        self.assertEqual(len(panes[1].findall('{*}text')),3)

    def test_tight_legend_rows_shrink_to_the_smallest_readable_size(self):
        figure=dict(kind='vector',height=200,program="""
            fig.legend([20,20,300,40],[['diamond','Across the valley',colors.orange.ink],['dot','Along the valley',colors.teal.ink]],{columns:1});
        """)
        art=ElementTree.fromstring(figures.render(figure))
        sizes={p.text:float(p.get('font-size')) for p in art.findall('{*}text')}
        self.assertEqual(sizes,{'Across the valley':14,'Along the valley':14})
        figure['program']=figure['program'].replace('300,40','300,30')
        with self.assertRaisesRegex(ValueError,'room for each symbol'):
            figures.render(figure)

    def test_matched_views_read_values_nested_under_view(self):
        program="fig.text(w/2,h/2,String(view.count),18);"
        flat=dict(kind='vector',height=200,program=program,views=[{'label':'Before','count':2},{'label':'After','count':5}])
        nested=dict(flat,views=[{'label':'Before','view':{'count':2}},{'label':'After','view':{'count':5}}])
        self.assertEqual(figures.render(nested),figures.render(flat))

    def test_links_stop_at_the_edges_of_labeled_boxes_and_nodes(self):
        figure=dict(kind='vector',height=220,program="""
            const a=fig.box([100,80,120,60],'Queue',colors.blue);
            const n=fig.node([500,110],'9','orange',20);
            fig.link(a,n,colors.blue,'8 jobs/s');
            fig.line([0,200],[10,200],colors.teal);
            fig.text(300,190,'Bold',18,colors.red,'middle','bold');
        """)
        art=ElementTree.fromstring(figures.render(figure))
        shaft=next(node for node in art.findall('{*}line') if node.get('stroke-width')=='3')
        # The arrow leaves the right edge of the box and stops short of the circle.
        self.assertAlmostEqual(float(shaft.get('x1')),224)
        self.assertLess(float(shaft.get('x2')),480)
        self.assertEqual(float(shaft.get('y1')),110)
        labels={node.text:node for node in art.findall('{*}text')}
        self.assertEqual(set(labels),{'Queue','9','8 jobs/s','Bold'})
        self.assertLess(float(labels['8 jobs/s'].get('y')),110)
        self.assertEqual(labels['Bold'].get('font-weight'),'700')
        # A role name and a palette entry give the same colors as their literal values.
        circle=art.find('{*}circle')
        self.assertNotIn(circle.get('stroke'),('orange','#ffffff'))
        self.assertTrue(all(node.get('stroke','#').startswith('#') for node in art.findall('{*}line')))

    def test_a_copy_of_the_headline_drawn_in_the_body_is_dropped(self):
        figure=dict(kind='vector',headline='Heat Spreads but Stays in the “Insulated” Rod',height=220,program="""
            fig.text(42,32,'Heat spreads but  stays in the "Insulated" rod',32,colors.black,'start');
            fig.textBox([40,60,600,40],'Heat Spreads but Stays in the “Insulated” Rod',{size:20});
            fig.text(42,120,'A hot spot gets lower and wider.',18,colors.neutral,'start');
        """)
        art=ElementTree.fromstring(figures.render(figure))
        self.assertEqual([node.text for node in art.iter('{http://www.w3.org/2000/svg}text')],['A hot spot gets lower and wider.'])
        only=dict(figure,program="fig.text(42,32,'Heat Spreads but Stays in the “Insulated” Rod',32);")
        with self.assertRaisesRegex(ValueError,'headline is shown above'):
            figures.render(only)

    def test_gray_or_thin_text_takes_the_dark_ink_at_a_readable_weight(self):
        figure=dict(kind='vector',height=220,program="""
            fig.text(40,40,'Thin gray note',15,colors.neutral,'start',500);
            fig.text(40,80,'Blue label',15,colors.blue,'start',700);
            fig.circle(60,130,16,colors.blue); fig.text(60,130,'1',16,'#ffffff');
            draw('text',{x:40,y:180,fill:'gray','font-size':15},'Raw gray text');
            fig.textBox([300,20,300,60],'Gray box text',{size:16,color:colors.neutral.ink,weight:400});
        """)
        art=ElementTree.fromstring(figures.render(figure))
        look={node.text:(node.get('fill'),node.get('font-weight')) for node in art.iter('{http://www.w3.org/2000/svg}text')}
        dark=look['Thin gray note'][0]
        self.assertNotIn(dark,('gray','#5e7476'))
        self.assertEqual({look[name] for name in ('Thin gray note','Raw gray text','Gray box text')},{(dark,'600')})
        self.assertEqual(look['Blue label'][1],'700')
        self.assertNotEqual(look['Blue label'][0],dark)
        self.assertEqual(look['1'][0],'#ffffff')

    def test_a_phrase_is_never_smaller_than_the_reading_size(self):
        figure=dict(kind='vector',height=260,program="""
            fig.text(40,40,'A small three word note',11,colors.blue,'start');
            draw('text',{x:40,y:80,'font-size':12},'Raw small phrase here');
            fig.text(40,120,'A formula note $x^2$',11,colors.blue,'start');
            fig.text(40,160,'0.25',11,colors.blue,'start'); fig.text(40,200,'two words',11,colors.blue,'start');
            fig.text(400,40,'Already large enough here',18,colors.blue,'start');
        """)
        art=ElementTree.fromstring(figures.render(figure))
        size={node.text:float(node.get('font-size')) for node in art.iter('{http://www.w3.org/2000/svg}text')}
        self.assertEqual((size['A small three word note'],size['Raw small phrase here']),(14,14))
        self.assertEqual((size['0.25'],size['two words'],size['Already large enough here']),(11,11,18))
        small=dict(figure,program="fig.text(40,120,'A formula note $x^2$',14,colors.blue,'start');")
        formula=lambda source: next(node for node in ElementTree.fromstring(figures.render(source)).iter('{http://www.w3.org/2000/svg}g')
                                    if node.get('aria-label'))[0].get('d')
        self.assertEqual(formula(dict(figure,program="fig.text(40,120,'A formula note $x^2$',11,colors.blue,'start');")),formula(small))

    def test_a_label_moves_past_a_stroke_or_shape_that_only_touches_its_edge(self):
        # The label starts at the axis line and ends at the edge of a tinted region, as chart notes often do.
        figure=dict(kind='vector',height=300,program="""
            fig.line([100,40],[100,260],colors.black,2);
            fig.rect({x:232,y:60,width:200,height:180,fill:colors.red.fill});
            fig.path([[100,120],[600,120]],colors.orange,'none',3);
            fig.text(100,120,'Sits on the line',16,colors.black,'start');
        """)
        art=ElementTree.fromstring(figures.render(figure))
        label=next(node for node in art.iter('{http://www.w3.org/2000/svg}text') if node.text=='Sits on the line')
        self.assertIsNone(label.get('paint-order'))
        self.assertNotEqual(float(label.get('y')),120)
        self.assertEqual(float(label.get('x')),100)

    def test_unicode_subscripts_are_drawn_small_and_low_in_the_page_face(self):
        # The page's face has no subscript glyphs; a fallback font drew them as specks beside the letter.
        figure=dict(kind='vector',height=200,program="fig.text(40,60,'a₁ and q₁₂ meet',20,colors.blue,'start'); fig.text(40,120,'No subscripts',20);")
        art=ElementTree.fromstring(figures.render(figure))
        ns='{http://www.w3.org/2000/svg}'
        label=next(node for node in art.iter(ns+'text') if node.text=='a')
        self.assertEqual([(part.text,part.get('font-size'),part.get('dy')) for part in label],
                         [('1','14.4','4.4'),(' and q',None,'-4.4'),('12','14.4','4.4'),(' meet',None,'-4.4')])
        self.assertEqual(len(next(node for node in art.iter(ns+'text') if node.text=='No subscripts')),0)

    def test_a_label_crossed_by_a_ring_is_moved_off_it(self):
        figure=dict(kind='vector',height=300,program="""
            draw('circle',{cx:300,cy:150,r:80,fill:'none',stroke:colors.black.ink,'stroke-width':2});
            fig.text(380,150,'On the ring',18);
            draw('circle',{cx:600,cy:150,r:5,fill:colors.blue.ink,stroke:colors.black.ink});
            fig.text(600,150,'On a dot',18);
        """)
        art=ElementTree.fromstring(figures.render(figure))
        place={node.text:(float(node.get('x')),float(node.get('y'))) for node in art.iter('{http://www.w3.org/2000/svg}text')}
        self.assertNotEqual(place['On the ring'],(380,150))
        self.assertEqual(place['On a dot'],(600,150))

    def test_a_stroke_that_cannot_be_seen_through_a_label_is_not_a_finding(self):
        # pipeline-1: the check reported 21 labels with a line through them. In 20 the line could not be seen: an edge drawn to
        # the centre of a tree node under the node's circle, or a pale grid line. The redraws for them looked the same to the reader.
        from vector_panel import vector_layout
        import layout_audit
        svg,_=vector_layout(dict(kind='vector',height=300,program="""
            fig.line([100,80],[300,80],colors.neutral.ink,2);
            fig.circle(200,80,18,colors.orange);
            fig.text(200,86,'12',16,colors.black,'middle');
            fig.circle(500,80,18,colors.orange);
            fig.line([400,80],[600,80],colors.neutral.ink,2);
            fig.text(500,86,'13',16,colors.black,'middle');
            fig.rect({x:100,y:160,width:300,height:40,fill:colors.blue.fill});
            fig.line([250,140],[250,220],'#e5e7eb',1);
            fig.text(250,186,'5 pts',16,colors.black,'middle');
            draw('polyline',{points:'420,250 700,252',stroke:colors.neutral.ink,'stroke-opacity':.26,'stroke-width':1,fill:'none'});
            fig.text(520,254,'Start',15,colors.black,'start','bold');
            draw('polyline',{points:'420,280 700,282',stroke:colors.neutral.ink,'stroke-opacity':.8,'stroke-width':1,fill:'none'});
            fig.text(520,284,'Finish',15,colors.black,'start','bold');
        """))
        look={node.text:node for node in ElementTree.fromstring(svg).iter('{http://www.w3.org/2000/svg}text')}
        # Under its node the edge is hidden: the label is left as drawn. Over the node it is seen: outlined and reported.
        self.assertEqual((look['12'].get('paint-order'),look['13'].get('paint-order')),(None,'stroke'))
        # A pale grid line: the label keeps its outline, and the check does not report it.
        self.assertEqual((look['5 pts'].get('paint-order'),look['5 pts'].get('data-crossing')),('stroke','pale'))
        # pipeline-2: a contour drawn at a quarter of its ink ran through "Start". It is as faint as a grid line.
        self.assertEqual((look['Start'].get('data-crossing'),look['Finish'].get('paint-order'),look['Finish'].get('data-crossing')),('pale','stroke',None))
        self.assertEqual(layout_audit.audit(svg)['crossed'],['13','Finish'])

    def test_a_label_crossed_by_a_line_is_outlined_and_the_empty_top_band_is_trimmed(self):
        from vector_panel import vector_layout
        figure=dict(kind='vector',height=300,program="""
            fig.rect({x:300,y:120,width:200,height:60,fill:colors.blue.fill,stroke:colors.blue.ink});
            fig.line([100,150],[900,150],colors.orange,2);
            fig.text(200,150,'On the line',18);
            fig.text(400,150,'In the box',18);
            fig.text(200,220,'Clear label',18);
        """)
        svg,height=vector_layout(figure)
        art=ElementTree.fromstring(svg)
        look={node.text:node for node in art.iter('{http://www.w3.org/2000/svg}text')}
        # A free label moves off the line to the nearest clear spot and needs no outline.
        self.assertEqual((look['On the line'].get('stroke'),float(look['On the line'].get('y'))<150),(None,True))
        self.assertEqual(look['In the box'].get('stroke'),look['In the box'].getparent().find('{*}rect').get('fill')
                         if hasattr(look['In the box'],'getparent') else art.find('{*}rect').get('fill'))
        self.assertIsNone(look['Clear label'].get('stroke'))
        # The first mark starts at y=120, so the view starts 10 units above it.
        self.assertEqual((height,art.get('viewBox'),art.get('height')),(190,'0 110 1000 190','190'))
        import layout_audit
        self.assertEqual(layout_audit.audit(svg)['crossed'],['In the box'])
        boxed=dict(figure,program=figure['program']+"fig.line([100,0],[100,300],colors.teal,2);fig.line([0,150],[100,150],colors.teal,2);for(let y=20;y<300;y+=12)fig.line([100,y],[900,y],colors.teal,1);")
        hemmed=ElementTree.fromstring(vector_layout(boxed)[0])
        still={node.text:node for node in hemmed.iter('{http://www.w3.org/2000/svg}text')}['On the line']
        self.assertEqual((still.get('y'),still.get('paint-order')),('150','stroke'))
        # A pale grid line through a label does not move it. The label keeps its outline.
        grid=dict(kind='vector',height=200,program="fig.line([100,100],[900,100],'#dce5ec',2);fig.text(400,100,'On the grid',20);")
        pale={node.text:node for node in ElementTree.fromstring(vector_layout(grid)[0]).iter('{http://www.w3.org/2000/svg}text')}['On the grid']
        self.assertEqual((pale.get('y'),pale.get('paint-order')),('100','stroke'))
        # A typeset formula moves off a dark stroke too, here a raw path, by the shortest clear move.
        typeset=dict(kind='vector',height=260,program="""
            draw('path',{d:'M420 60 L420 220',stroke:'#253445','stroke-width':2,fill:'none'});
            fig.text(400,150,'Reset to $0$: nothing precedes it',20,colors.black,'start');
        """)
        group=next(node for node in ElementTree.fromstring(vector_layout(typeset)[0]).iter('{http://www.w3.org/2000/svg}g') if node.get('role')=='img')
        shift=float(group[0].get('transform').split('(')[1].split()[0])
        self.assertTrue(420<shift<460 and group[0].get('stroke') is None,group[0].get('transform'))
        # A dot under a label does not hold it: the label moves off the line, clear of the dots,
        # and a label in a wide shaded region moves inside that region.
        scatter=dict(kind='vector',height=260,program="""
            fig.rect({x:300,y:40,width:400,height:200,fill:'#fde2c4'});
            fig.line([100,150],[900,150],colors.teal,2);
            fig.circle(430,150,4,colors.blue);fig.circle(430,128,4,colors.blue);
            fig.text(430,150,'Band label',20);
        """)
        band={node.text:node for node in ElementTree.fromstring(vector_layout(scatter)[0]).iter('{http://www.w3.org/2000/svg}text')}['Band label']
        self.assertEqual((band.get('stroke'),float(band.get('y'))>160),(None,True))
        # A label drawn on another label moves clear of it. A number keeps its place.
        stacked=dict(kind='vector',height=260,program="""
            fig.text(400,100,'A long first label here',20);
            fig.text(410,106,'second',16);
            fig.text(400,200,'Axis note beside a tick',20);
            fig.text(400,204,'0.5',16);
        """)
        placed={node.text:node for node in ElementTree.fromstring(vector_layout(stacked)[0]).iter('{http://www.w3.org/2000/svg}text')}
        self.assertNotEqual(placed['second'].get('y'),'106')
        self.assertEqual((placed['A long first label here'].get('y'),placed['0.5'].get('y')),('100','204'))
        # A typeset formula is an obstacle: the label does not move onto it.
        formula=dict(kind='vector',height=260,program="""
            fig.line([100,150],[900,150],colors.teal,2);
            fig.text(400,150,'On the line',20);
            fig.text(400,128,'$x^2 + y^2 = r^2$',20);
        """)
        moved={node.text:node for node in ElementTree.fromstring(vector_layout(formula)[0]).iter('{http://www.w3.org/2000/svg}text')}['On the line']
        self.assertGreater(float(moved.get('y')),150)
        embedded=vector_layout(figure,roles={})[1]
        self.assertEqual(embedded,300)

    def test_text_boxes_take_the_weight_words_and_sizes_that_text_takes(self):
        figure=dict(kind='vector',height=200,program="""
            fig.textBox([40,40,400,60],'Bold box title',{size:18.5,weight:'bold',align:'center'});
        """)
        art=ElementTree.fromstring(figures.render(figure))
        self.assertEqual([node.get('font-weight') for node in art.iter('{http://www.w3.org/2000/svg}text')],['700'])

    def test_a_long_chart_title_stays_larger_than_the_axis_label_under_it(self):
        figure=dict(kind='vector',height=320,program="""
            fig.axes([40,20,380,260],{x:[0,4],y:[0,6],title:'Command Plane: Same Torque Line',yLabel:'Motor 2 command',xLabel:'Motor 1 command'});
        """)
        art=ElementTree.fromstring(figures.render(figure))
        look={node.text:(float(node.get('font-size')),int(node.get('font-weight'))) for node in art.iter('{http://www.w3.org/2000/svg}text')}
        title=min(v for k,v in look.items() if k and ('Command Plane' in k or 'Torque Line' in k))
        self.assertGreaterEqual(title[0],look['Motor 2 command'][0])
        self.assertGreater(title[1],look['Motor 2 command'][1])
        self.assertEqual(look['Motor 2 command'],look['Motor 1 command'])

    def test_palette_entries_work_as_colors_in_shapes_text_boxes_and_raw_marks(self):
        figure=dict(kind='vector',height=220,program="""
            fig.rect({x:40,y:40,width:200,height:60,fill:colors.blue,stroke:colors.blue});
            fig.textBox([40,120,300,40],'Boxed words',{color:colors.orange});
            draw('circle',{cx:400,cy:70,r:20,fill:colors.teal,stroke:colors.teal});
            draw('text',{x:500,y:70,fill:colors.red,'font-size':16},'Raw words');
        """)
        art=ElementTree.fromstring(figures.render(figure))
        rect,circle=art.find('{*}rect'),art.find('{*}circle')
        self.assertTrue(all(node.get(key).startswith('#') for node in (rect,circle) for key in ('fill','stroke')))
        self.assertNotEqual(rect.get('fill'),rect.get('stroke'))
        look={node.text:node.get('fill') for node in art.iter('{http://www.w3.org/2000/svg}text')}
        self.assertTrue(look['Boxed words'].startswith('#') and look['Raw words'].startswith('#'))
        self.assertNotEqual(look['Boxed words'],look['Raw words'])

    def test_a_headline_variable_with_a_value_becomes_plain_text(self):
        panel=figures.canonical_panel_captions(dict(kind='vector',headline='Tracing Leaf $x_2 = 7$ Through a Scan'))
        self.assertEqual(panel['headline'],'Tracing Leaf x₂ = 7 Through a Scan')

    def test_four_matched_views_share_the_stated_size(self):
        figure=dict(kind='vector',height=300,views=[{'label':name} for name in 'ABCD'],
                    program="fig.text(w/2,h/2,Math.round(w)+' by '+Math.round(h),16);")
        art=ElementTree.fromstring(figures.render(figure))
        sizes={node.text for node in art.iter('{http://www.w3.org/2000/svg}text')}
        self.assertIn('209 by 264',sizes)
        for count,width in ((2,446),(3,288)):
            two=dict(figure,views=figure['views'][:count])
            self.assertIn(f'{width} by 264',{n.text for n in ElementTree.fromstring(figures.render(two)).iter('{http://www.w3.org/2000/svg}text')})

    def test_projected_axis_key_and_symbol_legend_use_their_lanes(self):
        figure=dict(kind='vector',height=240,program="""
            const p=fig.space3d([20,10,300,150],[[0,0,0],[2,2,2]]);
            p.triad([0,0,60]);
            p.symbol([1,1,1],'diamond',colors.teal.ink);
            fig.legend([330,10,390,34],[['diamond','Center',colors.teal.ink],['dot','Point',colors.blue.ink]]);
        """)
        art=ElementTree.fromstring(figures.render(figure))
        captions={p.text:(float(p.get('x')),float(p.get('y'))) for p in art.findall('{*}text')}
        for axis in 'xyz':
            self.assertTrue(all(7<value<53 for value in captions[axis]))
        self.assertLess(captions['Center'][0],captions['Point'][0])
        self.assertEqual(captions['Center'][1],captions['Point'][1])

    def test_saved_raw_labels_keep_highlighted_ticks_and_fit_edge_captions(self):
        panel = dict(kind='vector',height=320,program="""
            for (const v of [0,10,20,30,40]) fig.text(500,30+4*v,v,13,'#445577');
            fig.text(500,146,29,17,'#a06116');
            fig.text(90,265,'Each mark shows a component replacement on the timeline.',15);
            fig.guide([500,15],[500,285]);
        """)
        raw = ElementTree.fromstring(figures.render(dict(panel,fitLabels=False)))
        art = ElementTree.fromstring(figures.render(panel))
        labels = {node.text:node for node in art.findall('{*}text')}
        self.assertIn('30',{node.text for node in raw.findall('{*}text')})
        self.assertNotIn('30',labels)
        self.assertEqual(labels['29'].get('y'),'146')
        caption=labels['Each mark shows a component replacement on the timeline.']
        self.assertEqual(caption.get('text-anchor'),'start')
        self.assertEqual(caption.get('x'),'90')
        lines=art.findall('{*}line[@stroke-dasharray]')
        self.assertGreater(len(lines),1)
        self.assertTrue(all(not float(line.get('y1'))<146<float(line.get('y2')) for line in lines))

    def test_sampled_step_and_band_share_exact_change_coordinates(self):
        art=ElementTree.fromstring(figures.render(dict(kind='vector',height=245,program="""
            const f=fig.frame([20,10,220,200],[0,2],[0,2]);
            f.step([[0,2],[1,0],[2,1]],colors.blue.ink);
            f.stepBand([[0,1,2],[1,0,1],[2,.2,1.3]],colors.blue.fill);
            f.step([[0,2],[1,0],[2,1]],colors.teal.ink,{where:'mid'});
        """)))
        post,mid=[p.get('points') for p in art.findall('{*}polyline')]
        self.assertIn('130.00,10.00 130.00,210.00',post)
        self.assertIn('75.00,10.00 75.00,210.00',mid)
        self.assertIn('130.00,10.00 130.00,110.00',art.find('{*}polygon').get('points'))

    def test_mirrored_bars_use_a_shared_scale_and_prioritize_focus(self):
        art=ElementTree.fromstring(figures.render(dict(kind='vector',height=470,program="""
            const rows=Array.from({length:60},(_,i)=>i);
            fig.mirrorBars([150,10,700,440],{
                rows,left:rows.map(i=>i+1),right:rows.map(i=>i+1),
                labels:['Control','Variant'],rowLabel:'Size',valueLabel:'Observations',focus:[29]
            });
        """)))
        bars=art.findall('{*}rect')
        self.assertEqual([b.get('width') for b in bars[:60]],[b.get('width') for b in bars[60:]])
        labels=[label.text for label in art.findall('{*}text') if label.get('x')=='500']
        self.assertIn('29',labels)
        self.assertNotIn('30',labels)

    def test_mirrored_numeric_rows_retain_indices_after_ordering(self):
        art=ElementTree.fromstring(figures.render(dict(kind='vector',height=375,program="""
            const c=fig.mirrorBars([150,20,700,324],{rows:[60,40,20],
                left:[4,3,2],right:[8,7,6],focus:[0,2]});
            fig.text(...c.at(0,4,'left'),'First input');
        """)))
        labels={label.text:label for label in art.findall('{*}text')}
        self.assertLess(float(labels['60'].get('y')),float(labels['20'].get('y')))
        self.assertEqual(labels['60'].get('y'),labels['First input'].get('y'))

    def test_tight_axis_label_gap_uses_a_readable_minimum(self):
        program="fig.axes([20,20,720,139],{x:[0,1],y:[0,1],xLabel:'Time',xLabelGap:%d});"
        small=figures.render(dict(kind='vector',height=360,program=program%17))
        default=figures.render(dict(kind='vector',height=360,program=program%20))
        self.assertEqual(small,default)

    def test_relative_array_index_inside_vector_programs(self):
        art=ElementTree.fromstring(figures.render(dict(kind='vector',height=240,program="""
            const rows=['First','Last'];
            fig.text(80,50,rows.at(-1));
            fig.text(80,100,rows.at(-3) ?? rows.at());
        """)))
        self.assertEqual([p.text for p in art.findall('{*}text')],['Last','First'])

    def test_short_axes_keep_zero_without_printing_colliding_tick_labels(self):
        art=ElementTree.fromstring(figures.render(dict(kind='vector',height=240,program="""
            fig.axes([20,20,720,139],{x:[0,40],xTicks:[0,40],y:[-1,.4],yTicks:[-1,-.5,0,.2]});
        """)))
        labels=[mark.text for mark in art.findall('{*}text')]
        self.assertIn('−1',labels)
        self.assertEqual(labels.count('0'),2)
        self.assertNotIn('0.2',labels)

    def test_short_axes_fit_an_explicit_gap_when_two_headings_share_the_top(self):
        art=ElementTree.fromstring(figures.render(dict(kind='vector',height=240,program="""
            fig.axes([20,20,720,135],{x:[0,4],xLabel:'Time',xLabelGap:55,
                title:'Measurement',y:[-1,1],yLabel:'Distance'});
        """)))
        labels={mark.text:mark for mark in art.findall('{*}text')}
        self.assertGreater(float(labels['Time'].get('y')),float(labels['Distance'].get('y')))
        self.assertLess(float(labels['Time'].get('y')),155)

    def test_heatmap_uses_one_contiguous_raster_and_ascending_data_coordinates(self):
        import base64
        from io import BytesIO
        from PIL import Image

        panel = dict(kind='vector', height=360, program="""
            fig.heatmap([30,20,800,320],{
              columns:[0,1,2],rows:[5,6],values:[[0,1,2],[3,4,5]],
              range:[0,5],xLabel:'Position',yLabel:'Time',title:'Measured Field',
              legend:'PSD (dB re 1 amplitude unit²/Hz)'
            });
        """)
        art = ElementTree.fromstring(figures.render(panel))
        image, legend = art.findall('{*}image')
        self.assertTrue(image.get('clip-path').startswith('url(#autofig-raster-'))
        self.assertEqual(image.get('image-rendering'),'pixelated')
        for mark,size in [(image,(3,2)),(legend,(1,64))]:
            with Image.open(BytesIO(base64.b64decode(mark.get('href').split(',')[1]))) as png:
                self.assertEqual(png.size,size)
                self.assertEqual(png.getchannel('A').getextrema(),(255,255))
                self.assertGreater(sum(png.getpixel((0,0))[:3]),sum(png.getpixel((0,size[1]-1))[:3]))

    def test_saved_headings_and_leaders_avoid_paint_order_collisions(self):
        panel = dict(kind='vector',height=280,program="""
            fig.text(140,75,'Series Heading',18);
            fig.rect({x:32,y:71,width:600,height:120,fill:'#edf3f7'});
            fig.path([[300,111],[360,129],[412,129]],colors.blue.ink,1.8);
            fig.text(412,129,'Sample label',17,colors.blue.ink);
        """)
        art=ElementTree.fromstring(figures.render(panel))
        heading=next(el for el in art.findall('{*}text') if el.text=='Series Heading')
        self.assertLess(float(heading.get('y')),65)
        points=art.find('{*}polyline').get('points').split()
        self.assertLess(float(points[-1].split(',')[0]),390)

    def test_data_polyline_preserves_vertices_near_same_color_text(self):
        panel = dict(kind='vector',height=240,program="""
            const f=fig.frame([60,20,500,160],[0,2],[0,2]);
            f.path([[0,0],[1,1],[2,2]],colors.blue.ink);
            fig.text(560,20,'2.0',18,colors.blue.ink);
        """)
        art=ElementTree.fromstring(figures.render(panel))
        self.assertEqual(art.find('{*}polyline').get('points').split()[-1],'560.00,20.00')

    def test_spatial_scatter_accepts_named_palette_roles(self):
        panel = dict(kind='vector',height=250,program="""
            const f=fig.space3d([40,20,550,190],[[0,0,0],[2,2,2]]);
            f.scatter([[0,0,0],[0,1,0]],{groups:[1,0],palette:[colors.blue,colors.orange]});
        """)
        art=ElementTree.fromstring(figures.render(panel))
        tones=[circle.get('fill') for circle in art.findall('{*}circle')]
        self.assertEqual(len(set(tones)),2)
        self.assertTrue(all(tone.startswith('#') for tone in tones))

    def test_axes_and_frames_accept_ordinary_scalar_functions(self):
        panel=dict(kind='vector',title='',height=300,program="""
            const f=fig.axes([30,10,460,250],{
                x:[0,2],y:[0,4],xLabel:'Distance',yLabel:'Square',xTicks:[0,1,2],yTicks:[0,2,4]
            });
            f.curve(x=>x*x);
            const diagram=fig.frame([510,10,460,250],[0,2,0,4]);
            diagram.curve(x=>[x,x*x],0,2,colors.teal.ink);
        """)
        root=ElementTree.fromstring(figures.render(panel))
        lines=root.findall('{*}polyline')
        self.assertEqual([len(line.get('points').split()) for line in lines],[513,513])
        self.assertIn('Square',' '.join(root.itertext()))
        self.assertIn('Distance',' '.join(root.itertext()))

    def test_band_can_span_a_known_scalar_bound_with_one_expression(self):
        panel=dict(kind='vector',title='',height=240,program="""
            const f=fig.frame([150,25,600,180],[-1,1,0,1]);
            f.band(x=>x*x,0,-1,1,colors.orange.fill);
        """)
        svg=ElementTree.fromstring(figures.render(panel))
        points=svg.find('{*}polygon').get('points').split()
        self.assertEqual(len(points),1026)
        self.assertEqual(points[256],points[-257])

    def test_callout_finds_clear_space_beyond_a_busy_geometry_band(self):
        panel = dict(kind='vector', height=380, program="""
            for(let y=90;y<=270;y+=9) fig.line([20,y],[980,y],colors.blue.ink,2);
            fig.circle(500,180,6,colors.orange.ink);
            fig.callout([500,180],'Selected Contour',colors.orange.ink);
        """)
        root = ElementTree.fromstring(figures.render(panel))
        label = root.find('{*}text')
        for box in root.findall('{*}rect'):
            self.assertTrue(float(box.get('y')) + float(box.get('height')) < 90 or float(box.get('y')) > 270)
        self.assertEqual(label.text, 'Selected Contour')
        self.assertTrue(float(label.get('y')) < 90 or float(label.get('y')) > 270)

    def test_custom_axes_compute_a_gap_and_reuse_the_same_value_in_text(self):
        panel = dict(kind='vector',height=300,program="""
            const f=fig.axes([54,10,w-108,244],{x:[0,4],y:[0,8]});
            const gap=f.gap([2,4],[2,7],'Margin',colors.teal.ink);
            fig.text(w/2,280,'Remaining: '+gap);
        """)
        root=ElementTree.fromstring(figures.render(panel))
        self.assertIn('Margin 3',' '.join(root.itertext()))
        self.assertIn('Remaining: 3',' '.join(root.itertext()))
        self.assertEqual(len(root.findall('{*}line[@stroke-dasharray="4 4"]')),2)

    def test_paths_accept_a_line_width_in_place_of_a_fill(self):
        panel = dict(kind='vector',height=300,program="""
            const f=fig.frame([50,10,900,250],[0,2],[0,4]);
            f.path([[0,0],[1,1],[2,4]],colors.blue.ink,2.5);
            fig.path([[20,50],[50,50]],colors.teal.ink,4);
        """)
        paths = ElementTree.fromstring(figures.render(panel)).findall('{*}polyline')
        self.assertEqual([path.get('stroke-width') for path in paths], ['2.5','4'])
        self.assertTrue(all(path.get('fill') == 'none' for path in paths))

    def test_computed_gap_does_not_repeat_a_literal_numeric_caption(self):
        panel = dict(kind='vector',height=300,program="""
            const f=fig.frame([50,10,900,250],[0,4],[0,8]);
            f.gap([2,4],[2,7],String(3),colors.teal.ink);
        """)
        root=ElementTree.fromstring(figures.render(panel))
        self.assertEqual([label.text for label in root.findall('{*}text')], ['3'])

    def test_text_box_wraps_formulas_and_stays_in_matched_view(self):
        panel = dict(kind='vector',height=290,views=[{'label':'One'},{'label':'Two'}],program=r"""
            fig.textBox([30,40,215,110], 'Preserve the sample mean: $\mu = \frac{a+b}{2}$',
                        {size:23,minSize:17,weight:700,color:colors.teal.ink});
        """)
        root = ElementTree.fromstring(figures.render(panel))
        for view in root.findall('{*}svg'):
            proof = view.find('{*}g[@role="img"]')
            self.assertIn(r'\frac',proof.get('aria-label'))
            line = view.find('{*}text')
            self.assertEqual(line.get('x'), '32')
            self.assertTrue(40 < float(line.get('y')) < 150)

    def test_text_box_reports_when_its_view_cannot_hold_the_label(self):
        # A short label takes the clear space on its right. A long one still cannot fit.
        panel=dict(kind='vector',height=240,program="fig.textBox([50,20,40,40],'Displacement')")
        self.assertIn('Displacement',figures.render(panel))
        panel=dict(kind='vector',height=240,program="fig.textBox([50,20,40,40],'"+'Displacement of the mass '*12+"')")
        with self.assertRaisesRegex(ValueError, 'larger textBox'):
            figures.render(panel)

    def test_overflowing_caption_uses_clear_space_without_covering_a_neighbor(self):
        program="""
            fig.rect({x:20,y:15,width:334,height:190,fill:'#eef3f8'});
            fig.textBox([42,60,294,41],
                'Use the shared scale for every row. Give the reader room to compare both groups.',{size:15});
            fig.textBox([42,115,294,25],'Next Label',{size:15});
        """
        panel=dict(kind='vector',height=240,program=program)
        nodes=ElementTree.fromstring(figures.render(panel)).findall('{*}text')
        self.assertEqual([label.text for label in nodes][-2:],['groups.','Next Label'])
        self.assertGreater(float(nodes[-1].get('y'))-float(nodes[-2].get('y')),18)
        # With no line free below, the caption takes the clear width left inside its box.
        tighter=program.replace('[42,115,294,25]','[42,104,294,25]')
        nodes=ElementTree.fromstring(figures.render(dict(panel,program=tighter))).findall('{*}text')
        self.assertGreater(float(nodes[-1].get('y'))-float(nodes[-2].get('y')),18)
        # With no room below or beside it, the figure is still refused.
        with self.assertRaisesRegex(ValueError,'larger textBox'):
            figures.render(dict(panel,program=tighter.replace('width:334','width:320')))

    def test_label_box_accepts_a_single_line_in_an_ordinary_line_height(self):
        panel=dict(kind='vector',height=240,program="""
            fig.textBox([50,20,240,24],'Elapsed Time',{size:18,minSize:18,weight:400});
        """)
        label=ElementTree.fromstring(figures.render(panel)).find('{*}text')
        self.assertEqual(label.get('font-size'),'18')
        self.assertEqual(label.get('y'),'32.0')

    def test_label_box_promotes_small_requests_to_the_readable_floor(self):
        panel = dict(kind='composition', rows=['caption'], blocks={'caption': dict(
            kind='vector', height=44, program="fig.textBox([20,6,500,27],'A short note',{size:13})")})
        root = ElementTree.fromstring(figures.render(panel))
        label = next(label for label in root.iter('{http://www.w3.org/2000/svg}text')
                     if label.text == 'A short note')
        self.assertEqual(label.get('font-size'), '14')

    def test_box_preserves_authored_line_breaks_even_when_they_could_fit(self):
        panel = dict(kind='vector', height=240, program=r"""
            fig.textBox([32,20,420,66], 'Charge the cell\nMeasure terminal voltage');
        """)
        root = ElementTree.fromstring(figures.render(panel))
        self.assertEqual([label.text for label in root.findall('{*}text')],
                         ['Charge the cell', 'Measure terminal voltage'])

    def test_strip_keeps_narrowed_cells_brackets_and_state_changes_aligned(self):
        panel = dict(kind='vector', height=240, program="""
            const narrow=fig.strip([40,18,400,87],[7,[11,colors.teal,'solid']],{
              columns:4,brackets:[[1,1,'Remaining candidate',colors.teal]]
            });
            const track=fig.strip([40,118,400,32],['LOW','LOW','HIGH','LOW'],{
              tone:colors.blue,previous:'LOW',palette:{HIGH:colors.blue}
            });
            fig.text(narrow.x(1),180,track.changes+' Changes');
        """)
        root = ElementTree.fromstring(figures.render(panel))
        labels = {label.text: label for label in root.findall('{*}text')}
        self.assertEqual(float(labels['11'].get('x')), 290)
        self.assertEqual(labels['11'].get('fill'), '#ffffff')
        self.assertEqual(float(labels['HIGH'].get('x')), 290)
        self.assertEqual(float(labels['2 Changes'].get('x')), 290)
        self.assertIn('Remaining candidate', labels)
        chips = [node for node in root.findall('{*}rect') if float(node.get('y')) == 118]
        self.assertEqual([node.get('stroke') != 'none' for node in chips], [False, False, True, True])

    def test_sample_trace_separates_guide_labels_and_shares_cell_positions(self):
        panel = dict(kind='vector', height=340, program="""
            const p=fig.sampleTrace([42,18,700,240],[.2,.5,.8,.6],{
              range:[0,1],focus:[2],guides:[[.5,'Requested speed',colors.teal],
                [.51,'Observed speed',colors.purple]]
            });
            fig.strip([p.left,280,p.width,32],['Start','Ramp','Peak','Settle']);
        """)
        root = ElementTree.fromstring(figures.render(panel))
        labels = {label.text: label for label in root.findall('{*}text')}
        self.assertAlmostEqual(float(labels['Peak'].get('x')), float(labels['0.8'].get('x')))
        self.assertGreater(float(labels['Requested speed'].get('y')) -
                           float(labels['Observed speed'].get('y')), 32)

    def test_box_preserves_three_lines_with_typographic_spacing_when_tight(self):
        panel=dict(kind='vector',height=240,program="""
            fig.textBox([50,20,327,53],
                'The extra force changes the period, adds $2a$ to each spring and shifts the expected reading.',
                {size:17,color:colors.blue.ink});
        """)
        root=ElementTree.fromstring(figures.render(panel))
        self.assertEqual(sum(node.tag.endswith(('}g','}text')) for node in root),3)

    def test_filled_geometry_protects_the_closing_edge_of_a_face(self):
        from vector_labels import shape_stroke
        outline = shape_stroke('polygon', {'points':'0,0 100,0 100,100'})
        self.assertIn((50.0,50.0), outline)

    def test_orthographic_geometry_keeps_bounds_and_labels_in_their_view(self):
        program="""
            const p=fig.space3d([50,40,w-100,220],[[0,0,0],[1,1,2]]);
            p.box([0,0,0],[1,1,1],colors.blue.ink);
            p.box([0,0,1],[1,1,2],colors.teal.ink,colors.teal.fill);
            p.label([1,1,2],'Top Face',colors.teal.ink);
        """
        child=dict(kind='vector',height=300,program=program)
        drawing=ElementTree.fromstring(figures.render(
            dict(kind='composition',rows=['volume'],blocks={'volume':child})))
        shape=drawing.find('{*}svg')
        self.assertEqual(len(shape.findall('{*}polygon')),3)
        lines=shape.findall('{*}line')
        self.assertGreaterEqual(len(lines),12)
        for line in lines[:12]:
            self.assertTrue(all(50<=float(line.attrib[key])<=902 for key in ('x1','x2')))
            self.assertTrue(all(40<=float(line.attrib[key])<=260 for key in ('y1','y2')))
        self.assertIn('Top Face',' '.join(shape.itertext()))

    def test_computed_marks_keep_geometry_and_literal_text(self):
        panel=dict(kind='vector',title='Turn',height=400,program="""
          for(let i=0;i<4;i++)draw('circle',{cx:100+40*Math.cos(i*Math.PI/2),cy:50,r:5});
          draw('text',{x:10,y:12},'A < B');
        """)
        root=ElementTree.fromstring(figures.render(panel))
        self.assertEqual(root.attrib['viewBox'],'0 0 1000 400')
        self.assertEqual([round(float(c.attrib['cx'])) for c in list(root)[:4]],[140,100,60,100])
        self.assertEqual(root[-1].text,'A < B')

    def test_couplings_uses_the_same_matrix_for_edges_cells_and_labels(self):
        def snapshot(vertices, matrix):
            program=f'fig.couplings({vertices!r},{matrix!r},[400,35,150],[0,1])'
            return list(ElementTree.fromstring(figures.render(dict(kind='vector',title='State',program=program))))
        before=snapshot([['A',50,80],['B',130,35],['C',210,80]],[[2,-1,0],[-1,2,-1],[0,-1,2]])
        after=snapshot([['A',50,80],['C',210,80]],[[1.5,-.5],[-.5,1.5]])
        self.assertEqual(sum(mark.tag.endswith('}line') for mark in before),2)
        edges=[mark for mark in after if mark.tag.endswith('}line')]
        self.assertEqual([(e.get('x1'),e.get('x2')) for e in edges],[('50','210')])
        self.assertEqual(sum(mark.text=='-0.5' for mark in after),2)
        self.assertNotIn('B',[mark.text for mark in after])

    def test_local_arrow_marker_inherits_stroke(self):
        root=ElementTree.fromstring(figures.render(dict(kind='vector',title='Direction',program=
            "draw('line',{x1:0,y1:0,x2:8,y2:8,stroke:'teal','marker-end':'url(#arrow)'})")))
        self.assertEqual(root[0][0][0].get('fill'),'teal')
        self.assertEqual(root[1].get('marker-end'),'url(#'+root[0][0].get('id')+')')

    def test_active_markup_and_external_paints_are_rejected(self):
        for program in ["draw('line',{'marker-end':'url(https://example.org)'})","draw('script',{},'x')","draw('rect',{onclick:'x'})","draw('rect',{fill:'url(elsewhere)'})"]:
            with self.subTest(program=program),self.assertRaises(ValueError):
                figures.render(dict(kind='vector',title='Probe',program=program))

    def test_runaway_program_stops_and_the_next_panel_renders(self):
        with self.assertRaisesRegex(ValueError,'interrupted|timed out'):
            figures.render(dict(kind='vector',title='Loop',program='while(true){}'))
        svg=figures.render(dict(kind='vector',title='Next',program="draw('text',{x:10,y:20},'Ready')"))
        self.assertIn('Ready',svg)

    def test_text_accepts_numeric_letter_spacing(self):
        panel=dict(kind='vector',title='Key',program="draw('text',{x:5,y:20,'letter-spacing':1.2},'Outcome')")
        root=ElementTree.fromstring(figures.render(panel))
        self.assertEqual(root[0].attrib['letter-spacing'],'1.2')
        with self.assertRaises(ValueError):
            figures.render(dict(panel,program="draw('text',{'letter-spacing':'inherit'},'Outcome')"))

    def test_snapshots_share_coordinates_inside_separate_clipped_viewports(self):
        panel = dict(kind='vector', title='Observe a change',
                     program="fig.snapshots([20,30,600,300],[{label:'Start',v:2},{label:'Stop',v:7}],"
                             "s=>fig.text(50,60,s.v))")
        root = ElementTree.fromstring(figures.render(panel))
        views = root.findall('{*}svg')
        self.assertEqual(len(views), 2)
        self.assertLess(float(views[0].get('y')) + float(views[0].get('height')), float(views[1].get('y')))
        self.assertEqual([v.get('overflow') for v in views], ['hidden', 'hidden'])
        self.assertEqual([(v[0].get('x'), v[0].get('y'), v[0].text) for v in views],
                         [('50','60','2'), ('50','60','7')])

    def test_state_rows_show_changes_and_focus_independently(self):
        program = """fig.stateRows([25,12,500,200], ['Voltage','Mode'],
          [['Start',[10,'hold']], ['Adjust',[11,'hold'],0], ['Check',[11,'hold'],1]]);"""
        root = ElementTree.fromstring(figures.render(dict(kind='vector', title='State', program=program)))
        cells = root.findall('{*}rect')
        self.assertEqual(len(cells), 6)
        self.assertEqual([c.get('x') for c in cells], [cells[0].get('x'), cells[1].get('x')] * 3)
        self.assertEqual([c.get('fill') for c in cells].count('#d9e8fa'), 1)
        self.assertEqual(cells[2].get('fill'), '#d9e8fa')
        self.assertEqual(cells[5].get('stroke-width'), '3')
        values = root.findall('{*}text')
        self.assertEqual([v.text for v in values], ['Voltage','Mode','Start','10','hold','Adjust','11','hold','Check','11','hold'])

    def test_compare_keeps_matched_probes_in_equal_local_viewports(self):
        panel = dict(kind='vector', title='A shared point',
                     program="""fig.compare([30,20,940,300],[
                       {label:'Input', at:[200,120]}, {label:'Output', at:[210,110]}
                     ], (view,w,h) => {
                       fig.line([20,h-20],[w-20,h-20]);
                       fig.probe(view.at,'A',[-26,-24]);
                     })""")
        root = ElementTree.fromstring(figures.render(panel))
        left,right = root.findall('{*}svg')
        self.assertEqual([v.get('x') for v in (left,right)], ['30','514'])
        self.assertEqual([v.get('width') for v in (left,right)], ['456','456'])
        self.assertEqual([v.get('y') for v in (left,right)], ['51','51'])
        for view, x, y in ((left,200,120),(right,210,110)):
            self.assertEqual(view.get('overflow'),'hidden')
            label = view.find('{*}text')
            self.assertEqual((label.text, label.get('text-anchor')), ('A','end'))
            self.assertEqual((int(label.get('x')),int(label.get('y'))),(x-26,y-24))
            self.assertEqual([(int(dot.get('cx')),int(dot.get('cy'))) for dot in view.findall('{*}circle')],
                             [(x,y),(x,y)])

    def test_matched_bodies_grow_together_without_moving_foot_labels(self):
        panel = dict(kind='vector', height=200, views=[{'label':'Start'}, {'label':'End','note':True}],
                     program="""
                     fig.text(w/2,110,'Measurement');
                     if(view.note) {
                       fig.text(w/2,164,'$x^2$',18);
                       fig.textBox([50,188,w-100,32],'Meter reading');
                     }
                     """)
        root = ElementTree.fromstring(figures.render(panel))
        left, right = root.findall('{*}svg')
        self.assertEqual(left.get('height'),right.get('height'))
        self.assertGreaterEqual(float(right.get('height')),220)
        self.assertGreaterEqual(float(root.get('height')),float(right.get('y'))+float(right.get('height')))
        self.assertEqual(right.find('{*}text').get('y'),'110')
        self.assertEqual(right.find('{*}g').get('aria-label'),'$x^2$')

    def test_vector_views_use_shared_data_and_run_through_the_stream_and_revision(self):
        import json
        from app import events
        panel = dict(op='panel', id='paired', kind='vector', title='Read Both States',
                     height=240, views=[{'label':'Start','x':75},{'label':'Finish','x':85}],
                     data={'value':'A'},program="fig.probe([view.x,h/2],data.value);")
        first = next(events([json.dumps(panel)]))
        root = ElementTree.fromstring(first['svg'])
        self.assertEqual([label.text for label in root.findall('{*}text')], ['Start','Finish'])
        panes = root.findall('{*}svg')
        self.assertEqual([p.get('x') for p in panes], ['40','514'])
        self.assertEqual([p.get('width') for p in panes], ['446','446'])
        self.assertEqual([p.find('{*}circle').get('cx') for p in panes], ['75','85'])
        edit = dict(op='editVector', id='paired', edits=[dict(find='data.value',put='data.value+"!"')])
        changed = next(events([json.dumps(edit)], scene=[first['command']]))
        self.assertEqual(changed['command']['views'],panel['views'])
        self.assertEqual(changed['svg'].count('>A!</text>'),2)
        for invalid in (
            dict(panel,views=[]),dict(panel,views=[{'label':'Start'},{}]),
            dict(panel,viewBounds=[40,0,920,281]),dict(panel,viewBounds=[-1,0,920,200]),
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                figures.render(invalid)

    def test_state_rows_reject_inconsistent_or_unreadable_data(self):
        for box, rows in [
            ([0,0,600,220], "[['Start',[1,2]], ['Update',[3]]]"),
            ([0,0,600,220], "[['Start',[1,2]], ['Update',[3,4],2]]"),
            ([0,0,100,220], "[['Start',[1,'Value too wide']], ['Update',[3,4]]]"),
        ]:
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, 'State rows|more space'):
                panel = dict(kind='vector', title='State',
                             program=f"fig.stateRows({box},['Left','Right'],{rows})")
                figures.render(panel)

    def test_math_escapes_survive_ordinary_javascript_literals(self):
        program = r"""
          fig.text(50,30,'$P_{\mathrm{cr}}=\pi^2 EI/L^2$');
          fig.text(50,60,"At $|x|\leq 1$, use $\frac{1}{2}$.");
          fig.text(50,90,'$\sqrt{4}$');
          fig.text(50,120,'$\pi$');
          fig.text(50,150,'$\\pi$');
          fig.text(50,180,'$\mathbf F(x,y)=(0,x)$');
          fig.text(150,50,'ordinary text');
        """
        root = ElementTree.fromstring(figures.render(dict(kind='vector', title='Formula', program=program)))
        self.assertEqual([node.get('aria-label') for node in root[:-1]],
                         [r'$P_{\mathrm{cr}}=\pi^2 EI/L^2$', r'At $|x|\leq 1$, use $\frac{1}{2}$.',
                          r'$\sqrt{4}$',r'$\pi$',r'$\pi$',r'$\mathbf{F}(x,y)=(0,x)$'])
        self.assertEqual(root[-1].text, 'ordinary text')

    def test_compact_signed_and_primed_caption_math_stays_readable(self):
        from figures import canonical_panel_captions
        panel = dict(title="Compare $q$ and $-q$", key="For $z′=iz$, velocity is tangent.")
        self.assertEqual(canonical_panel_captions(panel),
                         dict(title="Compare q and −q", key="For z′=iz, velocity is tangent."))

    def test_math_control_words_end_before_subscripts_and_preserve_js_character_escapes(self):
        program = r"""
          fig.text(200,30,'$\sigma_x=\tau_{xy}+2\pi2$');
          fig.text(200,60,'$\x41_1=\u03c3_0+\u{03C4}_x$');
          fig.text(200,90,'$\\sigma_x$');
        """
        root = ElementTree.fromstring(figures.render(dict(kind='vector', title='Formula', program=program)))
        self.assertEqual([node.get('aria-label') for node in root],
                         [r'$\sigma_x=\tau_{xy}+2\pi2$', '$A_1=σ_0+τ_x$', r'$\sigma_x$'])

    def test_rect_helper_uses_the_same_validation_as_raw_rectangles(self):
        panel = dict(kind='vector',title='Frame',
                     program="fig.rect({x:20,y:20,width:100,height:50,rx:8,fill:'#e7eff2'});")
        mark = ElementTree.fromstring(figures.render(panel))[0]
        self.assertTrue(mark.tag.endswith('}rect'))
        self.assertEqual(mark.get('rx'), '8')
        with self.assertRaisesRegex(ValueError,'Unsupported vector element or attribute'):
            figures.render(dict(panel,program="fig.rect({x:20,onclick:'x'});"))

    def test_null_fill_draws_an_unfilled_path_instead_of_failing(self):
        # Claude passed null for "no fill" in a live comparison draw of a matched filter.
        panel=dict(kind='vector',height=240,program="""
            const f=fig.axes([40,10,400,200],{x:[0,4],y:[0,4]});
            f.path([[0,0],[2,3],[4,1]],colors.blue.ink,null,3);
            fig.path([[500,20],[600,120]],colors.teal.ink,null,2);
            draw('rect',{x:700,y:20,width:40,height:40,fill:'#eee',stroke:null,rx:null});""")
        root=ElementTree.fromstring(figures.render(panel))
        lines=[n for n in root.iter() if n.tag.endswith('}polyline')]
        self.assertEqual(len(lines),2)
        self.assertFalse([n for n in root.iter() if n.tag.endswith('}polygon')])
        self.assertTrue(all(n.get('fill')=='none' for n in lines))
        rect=[n for n in root.iter() if n.tag.endswith('}rect') and n.get('fill')=='#eee'][0]
        self.assertEqual((rect.get('stroke'),rect.get('rx')),('none',None))

    def test_tex_commands_starting_with_u_or_x_in_math_labels_parse(self):
        # Sol wrote \underbrace with a single backslash inside a JavaScript string.
        panel=dict(kind='vector',height=200,program=r"""
            fig.text(40,60,'$\underbrace{a+b}_{n}$',24,'#222','start');
            fig.text(40,140,'café \x41',20,'#222','start');""")
        root=ElementTree.fromstring(figures.render(panel))
        labels=[n.get('aria-label') or n.text for n in root.iter() if n.get('aria-label') or n.text]
        self.assertIn(r'$\underbrace{a+b}_{n}$',labels)
        self.assertIn('café A',labels)
        with self.assertRaisesRegex(ValueError,'Vector calculation failed'):
            figures.render(dict(panel,program=r"fig.text(40,60,'plain \u bad',20,'#222','start');"))

    def test_a_lone_dollar_sign_is_currency_and_a_long_chart_title_takes_clear_space(self):
        # Claude's Pareto chart had the axis label "Cost ($)"; its Fourier chart had a title 3 units too wide.
        from math_labels import prepare_label
        self.assertEqual(prepare_label('Cost ($), lower is better'),('Cost ($), lower is better',False))
        for broken in ('$x^2 and more','$x^2$ costs $ more'):
            with self.assertRaises(ValueError):
                prepare_label(broken)
        from vector_panel import vector_layout
        panel=dict(kind='vector',height=330,views=[dict(label='One',n=1),dict(label='Three',n=3),dict(label='Nine',n=9)],program="""
            fig.axes([22,10,w-34,300],{x:[0,1.8],y:[0,1.4],title:'Zoom Near the Jump at x = 0',xLabel:'Cost ($)'});""")
        svg=vector_layout(panel)[0]
        self.assertEqual((svg.count('Zoom Near'),svg.count('x = 0')),(3,3))
        self.assertIn('Cost ($)',svg)

    def test_matched_captions_share_a_first_line_and_typeset_words_use_the_label_face(self):
        # The reader: a caption was "not lined up between figures", and a second line was
        # "smaller ... for no reason" because only the first line held a symbol.
        from vector_panel import vector_layout
        import math_labels, vector_labels
        panel=dict(kind='vector',height=200,views=[dict(label='One',long=False),dict(label='Two',long=True)],program="""
            fig.textBox([20,100,w-40,60],view.long?'A caption long enough that it must wrap onto a second line in a narrow matched view here.':'Short caption.',{size:15,align:'center'});""")
        rows={}
        for node in ElementTree.fromstring(vector_layout(panel)[0]).iter('{http://www.w3.org/2000/svg}text'):
            if 'aption' in (node.text or '') and node.text[0] in 'AS':
                rows[node.text[0]]=node.get('y')
        self.assertEqual(rows['A'],rows['S'])
        self.assertEqual(math_labels.label_family(),vector_labels.boxed_font_family())
        plain=vector_labels.text_width('rest of the plan',16,600,family=vector_labels.boxed_font_family(),padding=0)
        typeset=math_labels.svg_math('rest of the plan $u$',16,600)[1]
        self.assertLess(abs(typeset-plain-9),6)

    def test_a_textbox_that_is_too_small_says_what_the_label_needs(self):
        # The reader: "it should provide enough info about the error.  How long the text was that exceeded the figure, etc."
        # Sol set a sum with limits in a textBox 32 units high and lost the figure twice with no number to act on.
        panel=dict(kind='vector',height=300,program=r"fig.textBox([40,40,424,32],'$T_h=\\sum_{i=0}^{3} T_i\\phi_i$',{size:17,align:'center'});fig.text(40,84,'Each hat is 1 at its node and 0 at the others.',15);")
        with self.assertRaisesRegex(ValueError,r'The textBox is 424 units wide and 32 units high\. At size \d+, the smallest it permits, the label is 1 line and needs \d+ units of height\.'):
            figures.render(panel)

    def test_a_formula_joined_from_string_pieces_keeps_its_tex_commands(self):
        # Sol's retry wrote '$\frac{2}{'+n+'}$' with one backslash. JavaScript read a form feed and rac, and the figure was lost.
        panel=dict(kind='vector',height=200,program=r"""
            const n=3;
            fig.text(40,60,'$q(x)\sin '+n+'x$  ·  Each lobe has area $\frac{2}{'+n+'}$',20);
            fig.text(40,110,'$b_'+n+'=2\cdot\frac{4}{'+n+'\cdot 2\pi}=\frac{4}{'+n+'\pi}$',20);
            fig.text(40,160,'First line\nnot a formula',20);""".replace(chr(92)*2,chr(92)))
        import vector_panel
        self.assertEqual(vector_panel.TEX_WORDS,vector_panel.tex_words())   # The stored list is the typesetter's list.
        labels=[n.get('aria-label') for n in ElementTree.fromstring(figures.render(panel)).iter() if n.get('aria-label')]
        self.assertEqual(labels,[r'$q(x)\sin 3x$  ·  Each lobe has area $\frac{2}{3}$'.replace(chr(92)*2,chr(92)),
                                 r'$b_3=2\cdot\frac{4}{3\cdot 2\pi}=\frac{4}{3\pi}$'.replace(chr(92)*2,chr(92))])

    def test_a_formula_in_a_template_literal_with_values_keeps_its_tex_commands(self):
        # retry-3, cache-stride-headline-slash edit-a: Sol wrote the formula in a template literal with ${...} values and one
        # backslash before each command. JavaScript read \f, \r and \b as control characters, and the figure was lost.
        panel=dict(kind='vector',height=200,data=dict(n=4,m=4),program=r"""
            const n=data.n,m=data.m;
            fig.text(40,60,`Line index = $\displaystyle\left\lfloor \frac{\mathrm{address}}{${n}}\right\rfloor \bmod ${m}$`,16);
            fig.text(40,110,`Plain ${n} and ${m}`,16);""")
        nodes=list(ElementTree.fromstring(figures.render(panel)).iter())
        # The typesetter has one style, so \displaystyle is dropped; \bmod is its own alias.
        self.assertEqual([n.get('aria-label') for n in nodes if n.get('aria-label')],
                         [r'Line index = $\left\lfloor \frac{\mathrm{address}}{4}\right\rfloor \;\mathrm{mod}\; 4$'])
        self.assertIn('Plain 4 and 4',[''.join(n.itertext()) for n in nodes if n.tag.endswith('text')])

    def test_a_formula_whose_program_put_back_only_some_backslashes_keeps_every_tex_command(self):
        # retry-2 and retry-3: Sol wrote one backslash before each command, then put the backslash back only where
        # JavaScript reads a control character (\f, \r, \b). The figure showed "lfloor", "mathrm", "sum" and "Delta" as letters.
        panel=dict(kind='vector',height=260,data=dict(n=4,m=4),program=r"""
            const n=data.n,m=data.m;
            fig.text(40,60,`Line index = $\lfloor \frac{\mathrm{address}}{${n}}\rfloor \bmod ${m}$`.replaceAll('\f','\\f').replaceAll('\r','\\r').replaceAll('\b','\\b'),16);
            fig.text(40,120,'$S_N(x)=\frac{4}{\pi}\sum_{k=0}^{N-1}\frac{\sin((2k+1)x)}{2k+1}$'.replace(/\f/g,'\\f'),20);
            const ratio='\frac{\Delta T}{\overline{\Delta T}}'.replace(/\f/,'\\f');
            fig.text(40,190,'$'+ratio+'=1$',20);""")
        nodes=list(ElementTree.fromstring(figures.render(panel)).iter())
        self.assertEqual([n.get('aria-label') for n in nodes if n.get('aria-label')],
                         [r'Line index = $\lfloor \frac{\mathrm{address}}{4}\rfloor \;\mathrm{mod}\; 4$',
                          r'$S_N(x)=\frac{4}{\pi}\sum_{k=0}^{N-1}\frac{\sin((2k+1)x)}{2k+1}$',
                          r'$\frac{\Delta T}{\overline{\Delta T}}=1$'])

    def test_a_doubled_backslash_before_a_command_and_a_bare_percent_sign_are_typeset(self):
        # pipeline-1: two first draws gave no figure. Sol wrote '$\u005c\u005csin x$', which is \\sin, and '$50\%\times50\%$',
        # which JavaScript reads as 50%\times50%. A matrix keeps its row breaks.
        panel=dict(kind='vector',height=260,program=r"""
            fig.text(40,60,'$\u005c\u005csin x$ Through $\u005c\u005csin 5x$',20);
            fig.text(40,120,'$50\%\times50\%=25\%$',20);
            fig.text(40,200,'$\\begin{bmatrix}1&2\\\\3&4\\end{bmatrix}$',20);""")
        nodes=list(ElementTree.fromstring(figures.render(panel)).iter())
        self.assertEqual(len([n for n in nodes if n.get('aria-label')]),3)

    def test_a_bracket_with_a_size_set_by_hand_is_typeset_at_its_usual_size(self):
        # pipeline-2: one first draw gave no figure. Sol wrote \max\bigl(...\bigr) in a recurrence. A big operator keeps its name.
        panel=dict(kind='vector',height=260,program=r"""
            fig.text(40,60,'$\\mathrm{Best}[j]=\\max\\bigl(\\mathrm{Best}[p(j)]+w_j,\;\\mathrm{Best}[j-1]\\bigr)$',20);
            fig.text(40,120,'$P\\Bigl(A\\,\\Bigm|\\,B\\Bigr)=\\biggl\\{\\frac{1}{2}\\biggr\\}$',20);
            fig.text(40,200,'$\\bigcup_i A_i=\\big[0,1\\big]$',20);""")
        nodes=list(ElementTree.fromstring(figures.render(panel)).iter())
        self.assertEqual(len([n for n in nodes if n.get('aria-label')]),3)

    def test_tex_spacing_and_brace_commands_in_math_labels_keep_their_backslash(self):
        # Claude and Sol wrote \, and \; with a single backslash. They were drawn as commas and semicolons.
        panel=dict(kind='vector',height=200,program=r"""
            fig.text(40,60,'$J(p)=[\,2\;\;-1\,;\;1\;\;2\,]$',22);
            fig.text(40,110,'$\{x\}$ and $a\\,b$',22);
            fig.text(40,160,'a\,b in plain text',20);""")
        root=ElementTree.fromstring(figures.render(panel))
        labels=[n.get('aria-label') or n.text for n in root.iter() if n.get('aria-label') or n.text]
        self.assertIn(r'$J(p)=[\,2\;\;-1\,;\;1\;\;2\,]$',labels)
        self.assertIn(r'$\{x\}$ and $a\,b$',labels)
        self.assertIn('a,b in plain text',labels)

    def test_a_matrix_written_in_raw_tex_keeps_its_rows(self):
        # Sol wrote a matrix with single-backslash commands, so \\ in the label was a TeX row break.
        panel=dict(kind='vector',height=200,program=r"""
            fig.text(40,60,'$R=\begin{bmatrix}5&6\\0&2\end{bmatrix}$',24,colors.black,'start');
            fig.text(40,140,'$\\begin{pmatrix}a&b\\\\c&d\\end{pmatrix}$',24,colors.black,'start');""")
        root=ElementTree.fromstring(figures.render(panel))
        labels=[n.get('aria-label') for n in root.iter() if n.get('aria-label')]
        self.assertEqual(labels,[r'$R=\begin{bmatrix}5&6\\0&2\end{bmatrix}$',r'$\begin{pmatrix}a&b\\c&d\end{pmatrix}$'])

    def test_a_sentence_that_runs_just_past_its_card_is_fitted_inside_it(self):
        # Sol set a 15-unit bold sentence in a 312-unit card; its last word ran into the next card.
        def drawn(sentence):
            panel=dict(kind='vector',height=320,program="""
                fig.rect({x:20,y:20,width:312,height:280,stroke:colors.neutral.fill,fill:'none',rx:12});
                fig.rect({x:344,y:20,width:312,height:280,stroke:colors.neutral.fill,fill:'none',rx:12});
                fig.text(38,270,'%s',15,colors.black,'start','bold');"""%sentence)
            root=ElementTree.fromstring(figures.render(panel))
            node=next(n for n in root.iter() if n.tag.endswith('text') and ''.join(n.itertext())==sentence)
            return node,text_box(node.attrib,sentence)
        node,box=drawn('Now both arrows are unit and perpendicular.')
        self.assertLessEqual(box[2]-3,332-5)
        self.assertGreaterEqual(float(node.get('font-size')),14)
        # The reader: "Text leaving figure on section 3". A much longer sentence gets a second line inside the card.
        panel=dict(kind='vector',height=320,program="""
            fig.rect({x:20,y:20,width:312,height:280,stroke:colors.neutral.fill,fill:'none',rx:12});
            fig.rect({x:344,y:20,width:312,height:280,stroke:colors.neutral.fill,fill:'none',rx:12});
            fig.text(38,200,'Subtract the shadow from the second column: the leftover is perpendicular.',15,colors.black,'start','bold');""")
        root=ElementTree.fromstring(figures.render(panel))
        lines=[n for n in root.iter() if n.tag.endswith('text')]
        self.assertEqual(' '.join(''.join(n.itertext()) for n in lines),'Subtract the shadow from the second column: the leftover is perpendicular.')
        self.assertEqual(len(lines),2)
        # The second-line code once replaced the figure's width, and the trimmed figure got a viewBox no browser can read.
        self.assertRegex(root.get('viewBox'),r'^0 \d+ 1000 \d+$')
        for n in lines:
            self.assertLessEqual(text_box(n.attrib,''.join(n.itertext()))[2]-3,332-5)
            self.assertGreaterEqual(float(n.get('font-size')),14)
        self.assertGreater(float(lines[1].get('y')),float(lines[0].get('y')))
        # With no free room for a second line the sentence stays as drawn, for the audit to report.
        panel['program']+="fig.text(38,182,'The first arrow keeps its direction.',15,colors.black,'start');fig.text(38,218,'The second arrow loses its shadow.',15,colors.black,'start');"
        root=ElementTree.fromstring(figures.render(panel))
        self.assertEqual(sum(1 for n in root.iter() if n.tag.endswith('text')),3)

    def test_stacked_lines_that_only_share_a_strip_keep_their_places(self):
        # A unit label 16 units under a sentence was moved onto the chart's top grid line.
        panel=dict(kind='vector',height=300,program="""
            fig.text(35,130,'Low-pass: take a 1 s moving average.',15,colors.black,'start');
            fig.text(35,146,'mV',14,colors.neutral,'start');
            fig.text(59,161,'14',13,colors.neutral,'end');
            fig.line([66,161],[308,161],colors.neutral.fill,1);""")
        root=ElementTree.fromstring(figures.render(panel))
        unit=next(n for n in root.iter() if ''.join(n.itertext())=='mV')
        self.assertEqual((float(unit.get('x')),float(unit.get('y'))),(35,146))

    def test_a_rectangle_with_an_outline_and_no_fill_is_not_filled_black(self):
        # Sol outlined six storyboard cards with a stroke and no fill; every card was drawn solid black.
        panel=dict(kind='vector',height=200,program="""
            fig.rect({x:20,y:20,width:300,height:160,stroke:colors.neutral.fill,rx:12});
            fig.rect({x:40,y:40,width:30,height:30,fill:colors.neutral.fill});
            fig.text(90,60,'Split the Rod',18,colors.black,'start','bold');""")
        root=ElementTree.fromstring(figures.render(panel))
        self.assertEqual([n.get('fill') for n in root.iter() if n.tag.endswith('rect')][:2],['none',root.findall('.//{*}rect')[1].get('fill')])
        self.assertNotEqual(root.findall('.//{*}rect')[1].get('fill'),'none')

    def test_a_formula_that_crosses_its_card_border_is_kept_and_fitted_inside(self):
        # The reader: "equation exceeds its zone. I do think the equation rendered in full latex should be there".
        # A sum with limits sat under a tick label and its lower limit crossed the card's border.
        import layout_audit
        command=dict(kind='vector',height=260,headline='Build the Hat Functions',program=r"""
            fig.rect({x:20,y:20,width:440,height:200,stroke:colors.neutral.ink,fill:'none',rx:12});
            fig.text(420,168,'3',15,colors.neutral,'middle');
            fig.text(330,202,'$T_h=\\sum_{i=0}^{3} T_i\\phi_i$',20,colors.black,'start');""")
        root=ElementTree.fromstring(figures.render(command))
        formula=next(n for n in root.iter() if n.get('role')=='img')
        self.assertEqual(formula.get('aria-label'),r'$T_h=\sum_{i=0}^{3} T_i\phi_i$')
        scale=float(re.search(r'scale\((\S+) ',formula[0].get('transform')).group(1))
        self.assertTrue(.75<=scale<1)
        found=layout_audit.audit_command(command)
        self.assertEqual((found['outside'],found['overlaps']),([],[]))
        self.assertEqual(found['shrunk'],[r'$T_h=\sum_{i=0}^{3} T_i\phi_i$'])

    def test_a_label_that_crosses_its_card_border_moves_inside_when_the_spot_is_free(self):
        panel=dict(kind='vector',height=260,program="""
            fig.rect({x:20,y:20,width:440,height:200,stroke:colors.neutral.ink,fill:'none',rx:12});
            fig.text(40,216,'Each hat is 1 at its node.',15,colors.black,'start','bold');""")
        root=ElementTree.fromstring(figures.render(panel))
        node=next(n for n in root.iter() if n.tag.endswith('text'))
        self.assertLessEqual(text_box(node.attrib,'Each hat is 1 at its node.')[3]-2,220-4)

    def test_two_labels_with_no_space_between_them_are_separated(self):
        # Sol ended an equation where the next label began: "...+T_3N_3N_1 spans both neighbors."
        import layout_audit
        command=dict(kind='vector',height=200,headline='Give Each Node a Hat',program="""
            fig.text(40,80,'Blue share of the weight',16,colors.blue,'start','bold');
            fig.text(226,80,'Orange share',16,colors.orange,'start','bold');
            fig.text(40,140,'00',16,colors.black,'start');fig.text(58,140,'|',16,colors.black,'start');""")
        self.assertEqual(layout_audit.audit_command(command)['joined'],[])
        root=ElementTree.fromstring(figures.render(command))
        at={''.join(n.itertext()):float(n.get('x')) for n in root.iter() if n.tag.endswith('text')}
        self.assertGreater(at['Orange share'],226)
        self.assertEqual((at['00'],at['|']),(40,58))   # Digits and a separator are one written value.

    def test_a_fraction_written_without_braces_is_typeset(self):
        # Sol wrote \\frac b2=3 in a completing-the-square storyboard; TeX reads one token for each part.
        panel=dict(kind='vector',height=200,program=r"""
            fig.text(40,50,'$\\frac b2=3$ and $\\frac\\pi2$',22,colors.blue,'start');
            fig.text(40,120,'$\\frac1{n}$ and $\\frac{a}{b}$',22,colors.blue,'start');""")
        root=ElementTree.fromstring(figures.render(panel))
        labels=[n.get('aria-label') for n in root.iter() if n.get('aria-label')]
        self.assertEqual(labels,[r'$\frac{b}{2}=3$ and $\frac{\pi}{2}$',r'$\frac{1}{n}$ and $\frac{a}{b}$'])

    def test_unicode_scripts_inside_a_formula_are_typeset_as_scripts(self):
        # Sol wrote (m⁻¹) inside a formula; the math face has no raised minus and drew an empty box.
        panel=dict(kind='vector',height=200,program="""
            fig.text(40,60,'$N_0=-1$ (m⁻¹) and $x₁²$',20,colors.black,'start');
            fig.text(40,120,'slopes $-1, +1\\ (\\mathrm{m}⁻¹)$',20,colors.black,'start');""")
        root=ElementTree.fromstring(figures.render(panel))
        labels=[n.get('aria-label') for n in root.iter() if n.get('aria-label')]
        self.assertEqual(labels[0],'$N_0=-1$ (m$^{-1}$) and $x_{1}^{2}$')
        self.assertIn('\\mathrm{m}^{-1}',labels[1])

    def test_a_square_root_written_without_braces_is_typeset(self):
        # Claude wrote \\sqrt2 t in a storyboard label; TeX reads one token after \\sqrt.
        panel=dict(kind='vector',height=200,program=r"""
            fig.text(40,50,'$x_1=-0.5\\cos\\sqrt2 t$',22,colors.blue,'start');
            fig.text(40,110,'$\\sqrt\\pi$ and $\\sqrt{ab}$',22,colors.blue,'start');""")
        root=ElementTree.fromstring(figures.render(panel))
        labels=[n.get('aria-label') for n in root.iter() if n.get('aria-label')]
        self.assertEqual(labels,[r'$x_1=-0.5\cos\sqrt{2} t$',r'$\sqrt{\pi}$ and $\sqrt{ab}$'])
