"""
show_fixes.py: corrections to shows.json that Archive.org's own labels get wrong. build_shows.py applies them on every rebuild; `python3 show_fixes.py` applies them to the file as it is.
Found by the audit of January 2027 (audit_lists.py repeats its checks). Not part of the served site.
"""
import json, re

# Another night's concert filed under a wrong date, and the only tape there. Checked song for song against the setlist of the real night. Old pages forward (_redirects).
MOVED = {'1978-04-04': '1978-04-14', '1978-11-08': '1979-11-08', '1979-12-29': '1977-12-29', '1980-06-27': '1980-06-20', '1981-11-11': '1985-11-11', '1984-01-20': '1984-10-20',
         '1984-04-08': '1988-04-08', '1987-03-28': '1988-03-28', '1989-08-20': '1980-08-20', '1989-09-09': '1988-09-09', '1989-09-27': '1980-09-27', '1991-10-04': '1981-10-04'}

# Venue and city where the tape has none, or says something that isn't a place. From the tape's own notes.
PLACE = {
    '1965-11-01': ('Studio recording', 'San Francisco, CA'), '1966-03-09': ('Practice session', 'Los Angeles, CA'), '1966-03-10': ('Practice session', 'Los Angeles, CA'),
    '1966-03-12': ('Danish Center', 'Los Angeles, CA'), '1966-06-01': ('Practice session', ''), '1966-07-01': ('Fillmore Auditorium', 'San Francisco, CA'),
    '1967-02-12': ('Studio session, date uncertain', 'San Francisco, CA'), '1967-11-03': ('Studio session', ''), '1968-09-12': ('Practice session', 'San Francisco, CA'),
    '1969-09-11': ('Family Dog at the Great Highway', 'San Francisco, CA'), '1970-01-01': ('Studio session, date uncertain', ''), '1971-09-28': ('Rehearsal', ''), '1971-09-30': ('Rehearsal', ''),
    '1976-05-18': ('Studio session', ''), '1977-03-01': ('Fan mix, spring 1977 tour', ''), '1978-01-02': ('Studio demo', ''), '1978-08-18': ('Studio session', ''),
    '1980-10-01': ('Dead Set album mixes', ''), '1988-06-01': ('Demo tape, spring 1988', ''), '1993-01-01': ('Fan compilation, 1993-1995', ''), '1995-01-01': ('Studio recordings, date uncertain', ''),
    '1970-11-13': ('46th Street Rock Palace', 'Brooklyn, NY'), '1970-11-14': ('46th Street Rock Palace', 'Brooklyn, NY'),
    # Rooms the tape labels had wrong (January 2027). Two sources or more each: JerryBase (ads and newspapers), gdshowsdb, jerrygarcia.com, other tapes of the night.
    '1966-01-29': ('Sound City Recording Studios', 'San Francisco, CA'), '1966-02-25': ('Empire Studios, Sunset Acid Test', 'Los Angeles, CA', 'Ivar Theater'),
    '1966-10-07': ('Fillmore Auditorium', 'San Francisco, CA', 'Winterland Arena'),      # moved from Winterland at the last minute
    '1966-10-31': ('Acid Test film soundtrack', 'San Francisco, CA'),      # they played California Hall that night, and no tape of it is known
    '1969-01-17': ('Robertson Gym, UC Santa Barbara', 'Santa Barbara, CA', 'Civic Auditorium'), '1970-06-13': ('Honolulu Civic Auditorium', 'Honolulu, HI', 'Red Vest, Oahu'),
    '1970-07-30': ("Lion's Share", 'San Anselmo, CA', 'The Matrix, San Francisco'), '1974-06-20': ('The Omni', 'Atlanta, GA', 'Atlanta Municipal Auditorium'), '1983-04-10': ('West Virginia University Coliseum', 'Morgantown, WV', 'Morgantown Civic Center'),
    # The third part is what the tape is labeled, so a search for it still finds the night. Checked and left alone: 1969-05-03 (two shows that day, this tape is Winterland), 1969-07-03 (a promoter and the poster say Colorado Springs), 1969-01-18, 1971-03-03, 1982-11-26.
    '1978-09-13': ('Gizah Sound and Light Theater, soundcheck', 'Giza, Egypt'), '1979-04-16': ('Club Front', 'San Rafael, CA'), '1981-05-07': ('The Tomorrow Show with Tom Snyder, NBC Studios', 'New York, NY'), '1978-11-25': ('Veterans Coliseum, canceled show', 'New Haven, CT'),
    '1966-12-05': ('Studio session', 'San Francisco, CA'), '1988-06-25': ('Buckeye Lake Music Center', 'Hebron, OH'), '1982-11-26': ('Bob Marley Performing Arts Center', 'Montego Bay, Jamaica'),
}

# One spelling per city.
CITY = {'New York City, NY': 'New York, NY', 'NYC, NY': 'New York, NY', 'Ithica, NY': 'Ithaca, NY', 'Layfayette, IN': 'Lafayette, IN', 'Hofman Estates, IL': 'Hoffman Estates, IL', 'Chicago , IL': 'Chicago, IL',
        'Monterey , CA': 'Monterey, CA', 'Sausalito CA': 'Sausalito, CA', 'Hamilton Ontario, CA': 'Hamilton, Ontario, Canada', 'Toronto, CA': 'Toronto, Ontario, Canada', 'Vancouver B.C., Canada': 'Vancouver, BC, Canada', 'Copenhagen, DE': 'Copenhagen, Denmark', 'Newcastle, EN': 'Newcastle-under-Lyme, England',
        'København (Copenhagen), Dänemark (Denmark)': 'Copenhagen, Denmark', 'Duesseldorf, Germany': 'Düsseldorf, Germany', 'Russelsheim, Germany': 'Rüsselsheim, Germany', "Donner's Summit, CA": 'Donner Summit, CA', 'San Framcisco, CA': 'San Francisco, CA'}

END = {'Ca': 'CA', 'California': 'CA', 'Il': 'IL', 'Indiana': 'IN', 'Oregon': 'OR', 'Fl': 'FL', 'Co.': 'CO', 'Nb': 'NE', 'NB': 'NE', 'D.C.': 'DC', 'EN': 'England', 'FR': 'France', 'GE': 'Germany', 'West Germany': 'Germany',
       'SP': 'Spain', 'SW': 'Sweden', 'ON': 'Ontario, Canada', 'Ontario': 'Ontario, Canada', 'British Columbia': 'BC, Canada'}

# The best-scored tape held only part of the night (one set, an acoustic set, a soundcheck, a mix). These hold more of it.
TAPE = {
    '1966-11-19': ('gd1966-11-19.sbd.miller.94106.sbeok.flac16', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1966-11-29': ('gd66-11-29.sbd.ret.20448.sbeok.shnf', 'sbd'),  # 64% of the setlist, now 86%
    '1967-08-05': ('gd1967-08-05.176008.sbd.flegel.miller.flac1648', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1967-10-22': ('gd1967-10-22.116228.sbd.kaplan.flac16', 'sbd'),  # 62% of the setlist, now 88%
    '1967-11-11': ('gd1967-11-11.141133.sbd.dalton.miller.sirmick.flac1644', 'sbd'),  # 56% of the setlist, now 78%
    '1968-02-03': ('gd1968-02-03.sbd.miller.97346.sbeok.flac16', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1969-02-07': ('gd1969-02-07.137392.sbd.wise.sirmick.sbeok.flac16', 'sbd'),  # 64% of the setlist, now 100%
    '1969-04-15': ('gd69-04-15.aud.miller.31435.sbeok.flacf', 'aud'),  # 33% of the setlist, now 93%
    '1969-06-22': ('gd69-06-22.aud.hanno.8836.sbefail.shnf', 'aud'),  # 18% of the setlist, now 100%
    '1969-07-03': ('gd1969-07-03.132377.sbd.miller.flac16', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1969-07-12': ('gd69-07-12.sbd-aud.hanno.4645.sbeok.shnf', 'mix'),  # 42% of the setlist, now 100%
    '1969-10-24': ('gd1969-10-24.aud.unknown.seaweed.122194.flac1644', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1969-11-02': ('gd1969-11-02.sbd.miller.32350.sbeok.flac16', 'sbd'),  # 46% of the setlist, now 100%
    '1969-11-07': ('gd1969-11-07.sbd.miller.119628.flac16', 'sbd'),  # now with song names
    '1970-02-05': ('gd1970-02-05.168280.aud.sbd.flegel.flac1644', 'mix'),  # 59% of the setlist, now 100%
    '1970-03-21': ('gd1970-03-21.late.aud.lee.pcrp.21779.shnf', 'aud'),  # 38% of the setlist, now 62%
    '1970-05-01': ('gd1970-05-01.sbd.miller.95683.sbeok.flac16', 'sbd'),  # 61% of the setlist, now 100%
    '1970-06-04': ('gd1970-06-04.123799.mtx.olsen.droncit.dusborne.flac16', 'sbd'),  # 12% of the setlist, now 96%
    '1970-09-17': ('gd70-09-17.aud.warner.16090.sbeok.shnf', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1970-09-18': ('gd70-09-18.sbd-aud.cotsman.17893.sbeok.shnf', 'mix'),  # 41% of the setlist, now 100%
    '1970-10-31': ('gd1970-10-31.122042.sbd.deluca.Digitalrbb.miller.flac1648', 'sbd'),  # 54% of the setlist, now 92%
    '1970-11-13': ('gd1970-11-13.179403.sbd.cassidy.minches.miller.t.flac1648', 'sbd'),  # new to the list
    '1970-11-14': ('gd1970-11-14.179273.sbd.cassidy.minches.miller.t.flac1648', 'sbd'),  # new to the list
    '1970-12-23': ('gd1970-12-23.132343.sbd.miller.flac16', 'sbd'),  # 50% of the setlist, now 100%
    '1971-01-21': ('gd1971-01-21.131516.aud.miller.flac24', 'aud'),  # 28% of the setlist, now 72%
    '1971-02-21': ('gd1971-02-21.sbd.miller.116618.flac16', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1971-02-24': ('gd1971-02-24.sbd.clevenger.6190.sbefail.shnf', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1971-05-29': ('gd71-05-29.aud.cotsman.19153.sbeok.shnf', 'aud'),  # 41% of the setlist, now 100%
    '1971-05-30': ('gd71-05-30.aud.miller.31968.sbeok.flacf', 'aud'),  # 48% of the setlist, now 95%
    '1971-08-05': ('gd1971-08-05.147720.fob-sonyecm22p.flegel.miller.kaslow-todd.boswell.smith.sirmick.flac16', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1971-10-31': ('gd1971-10-31.142426.sbd.gans.eaton.miller.flac1644', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1971-12-01': ('gd71-12-01.aud.minches-vernon.24765.sbeok.shnf', 'aud'),  # 40% of the setlist, now 100%
    '1972-05-07': ('gd72-05-07.sbd-aud.clugston.9193.sbeok.shnf', 'mix'),  # 46% of the setlist, now 96%
    '1972-05-24': ('gd1972-05-24.aud.jones.macdonald.sirmick.24068.sbeok.shnf', 'aud'),  # 28% of the setlist, now 80%
    '1972-07-22': ('gd1972-07-22.sbd.miller.94112.sbeok.flac16', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1972-09-10': ('gd1972-09-10.163863.sbd.miller.gems.flac16', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1972-09-16': ('gd72-09-16.sbd.cotsman.9247.sbeok.shnf', 'sbd'),  # 29% of the setlist, now 100%
    '1972-10-24': ('gd1972-10-24.sonyecm250.unknown.miller.97614.sbeok.flac16', 'aud'),  # 22% of the setlist, now 100%
    '1972-10-27': ('gd72-10-27.sbd-aud.cousinit.19630.sbeok.shnf', 'mix'),  # 46% of the setlist, now 89%
    '1972-11-13': ('gd72-11-13.aud.hanno.10089.sbeok.shnf', 'aud'),  # 9% of the setlist, now 100%
    '1973-02-28': ('gd73-02-28.sbd.weiner.15386.sbeok.shnf', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1973-03-30': ('gd73-03-30.sbd-aud.cotsman.11616.sbeok.shnf', 'mix'),  # second pass, January 2027: a fuller tape of the night
    '1973-09-15': ('gd73-09-15.aud-sbd.cotsman.16174.sbeok.shnf', 'mix'),  # 48% of the setlist, now 100%
    '1973-09-20': ('gd73-09-20.aud-sbd.cotsman.11618.sbeok.shnf', 'mix'),  # 42% of the setlist, now 95%
    '1974-02-24': ('gd1974-02-24.sbd.serafin.hollister.200.shnf', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1974-09-09': ('gd1974-09-09.135655.sbd.new.patched.miller.flac16', 'sbd'),  # 63% of the setlist, now 95%
    '1976-07-16': ('gd76-07-16.menke.cribbs.16943.sbeok.shnf', 'aud'),  # 43% of the setlist, now 95%
    '1976-09-30': ('gd1976-09-30.137537.mtx.dusborne.flac16', 'sbd'),  # 37% of the setlist, now 89%
    '1976-10-03': ('gd76-10-03.aud.weiner.19415.sbeok.shnf', 'aud'),  # 30% of the setlist, now 85%
    '1976-10-09': ('gd76-10-09.aud.vernon.10179.sbeok.shnf', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1977-02-27': ('gd77-02-27.bertrando.vernon.10378.sbeok.shnf', 'aud'),  # 24% of the setlist, now 94%
    '1977-05-01': ('gd77-05-01.aud.goodbear.11941.sbeok.shnf', 'aud'),  # 28% of the setlist, now 100%
    '1977-05-03': ('gd1977-05-03.aud.glassberg.motb.0042.86241.flac16', 'aud'),  # 50% of the setlist, now 91%
    '1977-09-28': ('gd1977-09-28.157428.aud.motb.0229.flac16', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1977-10-06': ('gd77-10-06.sbd.gorinsky.5804.sbeok.shnf', 'sbd'),  # 28% of the setlist, now 100%
    '1977-10-07': ('gd1977-10-07.sbd-set2.miller.80753.sbeok.flac16', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1978-01-15': ('gd78-01-15.sbd-aud.citsman.13252.sbeok.shnf', 'mix'),  # 56% of the setlist, now 100%
    '1978-02-04': ('gd78-02-04.aud.vernon.12199.sbeok.shnf', 'aud'),  # 44% of the setlist, now 100%
    '1978-04-06': ('gd1978-04-06.sbd.miller.81307.sbeok.flac16', 'sbd'),  # now with song names
    '1978-05-06': ('gd78-05-06.sbd-aud.cotsman.13726.sbeok.shnf', 'mix'),  # 29% of the setlist, now 100%
    '1978-05-13': ('gd78-05-13.rolfe.weiner.17406.sbeok.shnf', 'aud'),  # 47% of the setlist, now 100%
    '1978-05-16': ('gd78-05-16.akg.weiner.8333.sbeok.shnf', 'aud'),  # 26% of the setlist, now 100%
    '1978-08-30': ('gd78-08-30.aud.wiley.11479.sbeok.shnf', 'aud'),  # 56% of the setlist, now 100%
    '1978-11-16': ('gd78-11-16.nak300.wiley.11487.sbeok.shnf', 'aud'),  # 50% of the setlist, now 100%
    '1978-11-24': ('gd78-11-24.fm.braverman.8364.sbeok.shnf', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1978-12-19': ('gd78-12-19.aud-sony.wagner.19507.sbeok.flacf', 'aud'),  # 52% of the setlist, now 95%
    '1978-12-27': ('gd78-12-27.aud-schug.warner.21480.sbeok.shnf', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1979-02-03': ('gd1979-02-03.154522.aud.clugston.flac16', 'aud'),  # 57% of the setlist, now 95%
    '1979-02-04': ('gd1979-02-04.154716.aud.clugston.flac1648', 'aud'),  # 45% of the setlist, now 100%
    '1979-02-10': ('gd1979-02-10.sonyecm250.walker-scotton.miller.fix.97354.sbeok.flac16', 'aud'),  # 53% of the setlist, now 100%
    '1979-06-28': ('gd1979-06-28.179020.sbd.miller.flac1648', 'sbd'),  # 43% of the setlist, now 100%
    '1979-08-14': ('gd79-08-14.aud.munder.9563.sbeok.shnf', 'aud'),  # 37% of the setlist, now 100%
    '1979-10-24': ('gd1979-10-24.151424.sbd.gems.flac16', 'sbd'),  # 41% of the setlist, now 100%
    '1979-10-25': ('gd79-10-25.set1aud-set2sbd.miller.22792.sbeok.shnf', 'mix'),  # 47% of the setlist, now 100%
    '1979-12-27': ('gd1979-12-27.senn421.walker-scotton.miller.89199.flac16', 'aud'),  # 42% of the setlist, now 89%
    '1980-05-10': ('gd1980-05-10.110830.fob.nak700.glassberg.motb0161.flac16', 'aud'),  # 38% of the setlist, now 100%
    '1980-05-29': ('gd80-05-29.aud.vernon.14836.sbeok.shnf', 'aud'),  # 45% of the setlist, now 95%
    '1980-05-31': ('gd80-05-31.aud.munder.11927.sbeok.shnf', 'aud'),  # 52% of the setlist, now 100%
    '1980-06-05': ('gd80-06-05.senn421.jeffm.4663.sbeok.shnf', 'aud'),  # 43% of the setlist, now 91%
    '1980-06-29': ('gd1980-06-29.128523.naks.mason.flac16', 'aud'),  # 40% of the setlist, now 95%
    '1980-08-20': ('gd80-08-20.naks.munder.8740.sbeok.shnf', 'aud'),  # 53% of the setlist, now 100%
    '1980-08-31': ('gd80-08-31.senn421-wise.popi.7456.sbeok.shnf', 'aud'),  # 48% of the setlist, now 100%
    '1980-09-06': ('gd80-09-06.sbd_aud.miller.25560.sbeok.shnf', 'mix'),  # 54% of the setlist, now 100%
    '1980-09-25': ('gd80-09-25.menke.vernon.7303.sbeok.shnf', 'aud'),  # 25% of the setlist, now 96%
    '1980-09-27': ('gd80-09-27.sbd.clugston.11590.sbeok.shnf', 'sbd'),  # 30% of the setlist, now 97%
    '1980-10-02': ('gd1980-10-02.sbd.aud.miller.114364.flac16', 'mix'),  # 29% of the setlist, now 100%
    '1980-10-03': ('gd1980-10-03.nak700.ellner.koucky.89128.sbeok.flac16', 'aud'),  # 37% of the setlist, now 100%
    '1980-10-04': ('gd80-10-04.sbd.blanchard.14989.sbeok.shnf', 'sbd'),  # 44% of the setlist, now 94%
    '1980-10-06': ('gd1980-10-06.nak700.ellner.koucky.89169.sbeok.flac16', 'aud'),  # 31% of the setlist, now 97%
    '1980-10-07': ('gd1980-10-07.151440.sbd.1st-gen.miller.fix.t.flac16', 'sbd'),  # 15% of the setlist, now 96%
    '1980-10-10': ('gd1980-10-10.mtx.chappell.sb03.28740.flac16', 'sbd'),  # 29% of the setlist, now 97%
    '1980-10-11': ('gd1980-10-11.142012.sbd.smith.miller.clugston.flac2496', 'sbd'),  # 31% of the setlist, now 97%
    '1980-10-13': ('gd1980-10-13.137297.sbd.bershaw-composite.flac16', 'sbd'),  # 32% of the setlist, now 93%
    '1980-10-14': ('gd1980-10-14.155412.sbd.miller.flac24', 'sbd'),  # 62% of the setlist, now 100%
    '1980-10-25': ('gd80-10-25.aud.wiley.8726.sbefail.shnf', 'aud'),  # 3% of the setlist, now 100%
    '1980-10-29': ('gd80-10-29.wise.larson.1953.sbeok.shnf', 'aud'),  # 37% of the setlist, now 96%
    '1980-11-29': ('gd80-11-29.wise.sacks.2409.sbeok.shnf', 'aud'),  # 45% of the setlist, now 100%
    '1981-03-05': ('gd81-03-05.wise.lutch.3920.sbeok.shnf', 'aud'),  # 38% of the setlist, now 95%
    '1981-03-06': ('gd81-03-06.wise.lutch.3921.sbeok.shnf', 'aud'),  # 39% of the setlist, now 100%
    '1981-03-13': ('gd1981-03-13.175256.sbd.miller.remaster.flac1644', 'sbd'),  # 25% of the setlist, now 100%
    '1981-03-14': ('gd1981-03-14.nak700.glassberg.motb.84826.sbeok.flac16', 'aud'),  # 52% of the setlist, now 95%
    '1981-05-17': ('gd1981-05-17.aud.munder.9000.sbeok.shnf', 'aud'),  # 39% of the setlist, now 100%
    '1981-07-11': ('gd81-07-11.senn441.munder.7370.sbeok.shnf', 'aud'),  # 48% of the setlist, now 96%
    '1982-02-17': ('gd82-02-17.sbd.braverman.15033.sbeok.shnf', 'sbd'),  # second pass, January 2027: a fuller tape of the night
    '1982-03-13': ('gd82-03-13.martin.warner.21918.sbeok.flacf', 'aud'),  # 42% of the setlist, now 100%
    '1982-04-08': ('gd82-04-08.fob-senn421.miller.14543.sbeok.shnf', 'aud'),  # 50% of the setlist, now 100%
    '1982-07-29': ('gd82-07-29.fob-senn421.wise.4981.sbeok.shnf', 'aud'),  # 42% of the setlist, now 95%
    '1983-04-19': ('gd1983-04-19.fob.nak700.rolfe.vernon-minor.83761.sbeok.flac16', 'aud'),  # 55% of the setlist, now 90%
    '1983-04-23': ('gd1983-04-23.fob.senn421.coyotte.muletaper.88482.sbeok.flac16', 'aud'),  # 50% of the setlist, now 100%
    '1983-05-14': ('gd1983-05-14.fob.sonyecm220t.keshavan.miller.fix.94515.sbeok.flac16', 'aud'),  # 47% of the setlist, now 93%
    '1983-09-24': ('gd83-09-24.neumann.wiley.9200.sbeok.shnf', 'aud'),  # 48% of the setlist, now 95%
    '1984-06-29': ('gd84-06-29.senn.willy.14682.sbeok.shnf', 'aud'),  # 53% of the setlist, now 100%
    '1984-10-14': ('gd84-10-14.nak300.jeffm.3592.sbeok.shnf', 'aud'),  # 45% of the setlist, now 95%
    '1984-10-27': ('gd84-10-27.senn.vernon.17414.sbeok.shnf', 'aud'),  # 15% of the setlist, now 100%
    '1984-10-31': ('gd1984-10-31.142422.sbd.miller.flac1648', 'sbd'),  # 5% of the setlist, now 100%
    '1986-03-28': ('gd86-03-28.neumann-hogan.hogan.5004.sbeok.shnf', 'aud'),  # 50% of the setlist, now 94%
    '1986-03-31': ('gd86-03-31.aud.eD.13463.sbeok.shnf', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1986-06-26': ('gd86-06-26.sony-ecm.miller.25616.sbeok.shnf', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1986-06-30': ('gd86-06-30.aud.eD.12935.sbeok.shnf', 'aud'),  # 53% of the setlist, now 100%
    '1987-06-28': ('gd87-06-28.bille.kerbel.8140.sbeok.shnf', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1987-09-11': ('gd87-09-11.schoeps.dipietro.8906.sbeok.shnf', 'aud'),  # 56% of the setlist, now 100%
    '1988-06-22': ('gd88-06-22.sennheiser.ladner.17349.sbeok.shnf', 'aud'),  # 50% of the setlist, now 100%
    '1988-06-25': ('gd88-06-25.schoeps-fob.unknown.8478.sbeok.shnf', 'aud'),  # 0% of the setlist, now 100%
    '1988-07-30': ('gd88-07-30.nak700-reutelhuber.miller.21092.sbeok.shnf', 'aud'),  # 50% of the setlist, now 95%
    '1989-02-06': ('gd1989-02-06.sbd.walker.scotton-miller.107030.flac16', 'sbd'),  # now with song names
    '1989-05-27': ('gd1989-05-27.155440.UltraMatrix.sbd.cm.miller.t.flac16', 'sbd'),  # 53% of the setlist, now 100%
    '1989-07-13': ('gd1989-07-13.140397.UltraMatrix.sbd.mc.miller.flac1644', 'sbd'),  # 50% of the setlist, now 100%
    '1989-07-19': ('gd1989-07-19.138808.sbd.miller.fixed.flac24', 'sbd'),  # now with song names
    '1990-07-04': ('gd1990-07-04.sbd.miller.tetzeli.fix-26351.81523.sbeok.flac16', 'sbd'),  # now with song names
    '1990-10-30': ('gd1990-10-30.mtx.dusborne.126879.flac16', 'sbd'),  # now with song names
    '1992-05-21': ('gd1992-05-21.sbd.miller.92355.sbeok.flac16', 'sbd'),  # now with song names
    '1992-06-22': ('gd1992-06-22.dsbd.miller.32490.sbeok.flac16', 'sbd'),  # 56% of the setlist, now 100%
    '1992-12-03': ('gd92-12-03.neumann.vernon.9474.sbeok.shnf', 'aud'),  # 40% of the setlist, now 93%
    '1992-12-05': ('gd92-12-05.akg460.wiley.8757.sbeok.shnf', 'aud'),  # 50% of the setlist, now 100%
    '1994-02-26': ('gd94-02-26.neumann.miller.18095.sbeok.shnf', 'aud'),  # 53% of the setlist, now 93%
    '1994-03-28': ('gd1994-03-28.senn441.lynch.34561.flac16', 'aud'),  # 47% of the setlist, now 100%
    '1994-04-06': ('gd94-04-06.schoeps.ladner.10311.sbeok.shnf', 'aud'),  # 5% of the setlist, now 89%
    '1994-04-08': ('gd94-04-08.schoeps.ladner.10503.sbeok.shnf', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1994-06-13': ('gd94-06-13.schoeps.pujol.8239.sbeok.shnf', 'aud'),  # 27% of the setlist, now 93%
    '1994-07-26': ('gd1994-07-26.AKG451.Darbys2nd.120292.Flac2448', 'aud'),  # 5% of the setlist, now 81%
    '1994-08-01': ('gd94-08-01.neumann.nawrocki.12522.sbeok.shnf', 'aud'),  # 56% of the setlist, now 94%
    '1994-08-03': ('gd94-08-03.fob-schoeps.sisler-pujol.20291.sbeok.shnf', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1994-09-16': ('gd94-09-16.akg.seff.2642.sbeok.shnf', 'aud'),  # 43% of the setlist, now 76%
    '1994-12-18': ('gd94-12-18.akg.ladner.13530.sbeok.shnf', 'aud'),  # second pass, January 2027: a fuller tape of the night
    '1995-02-25': ('gd1995-02-25.aud.seff.4777.shnf', 'aud'),  # 20% of the setlist, now 100%
    '1995-05-24': ('gd1995-05-24.nuemannKM140.unknown.larson.35153.sbeok.flac16', 'aud'),  # 17% of the setlist, now 83%
    '1995-06-21': ('gd95-06-21.naks.5971.sbeok.shnf', 'aud'),  # 7% of the setlist, now 93%
}

# One name per room, checked by hand against the setlist database (January 2027). Names that differ because they are different rooms stay apart: the Oakland arena and stadium, the Felt Forum
# and Madison Square Garden, and Oakland Auditorium, which became Henry J. Kaiser in 1985. Old spellings can still be searched (`aka`, with fold() in index.html and functions/mcp.js).
SAME_ROOM = {
    ('Chicago, IL', 'Kinetic Playground'): ['Electric Theater'], ('Philadelphia, PA', 'Philadelphia Civic Center'): ['Philadelphia Civic Arena'],
    ('Santa Barbara, CA', 'Robertson Gym, UC Santa Barbara'): ['Robertson Gym, U.C.S.B.'], ('Cleveland, OH', 'Allen Theatre'): ['Allan Theater'],
    ('Santa Barbara, CA', 'Harder Stadium, UC Santa Barbara'): ['Stadium, U.C Santa Barbara', 'Campus Stadium - University Of California', 'Campus Stadium, UC Santa Barbara'],
    ('Monterey, CA', 'Laguna Seca Raceway'): ['Laguna Seca Recreation Area'], ('Munich, Germany', 'Olympiahalle'): ['Olympia Halle'], ('Essen, Germany', 'Grugahalle'): ['Gruga Halle'],
    ('Cincinnati, OH', 'Riverbend Music Center'): ['River Bend Music Center'], ('Rotterdam, Netherlands', 'De Doelen'): ['Rotterdam Civic Hall'], ('Orlando, FL', 'Orlando Arena'): ['Sports Arena'],
    ('Fresno, CA', 'Selland Arena'): ['Fresno Convention Center'], ('Oklahoma City, OK', 'Civic Center Music Hall'): ['Oklahoma City Music Hall'],
    ('Amsterdam, Netherlands', 'Club Melk Weg'): ['Melk Weg'],
    ('Ann Arbor, MI', 'Crisler Arena, University of Michigan'): ['Crisler Arena', 'Crisler Arena - University of Michigan'],
    ('Atlanta, GA', 'Fox Theatre'): ['Fox Theater'],
    ('Austin, TX', 'Austin Municipal Auditorium'): ['The Auditorium'],
    ('Berkeley, CA', 'Berkeley Community Theatre'): ['Berkeley Community Theater'],
    ('Berkeley, CA', 'Greek Theatre, University of California'): ['Greek Theatre, U. Of California', 'Greek Theatre - University of California', 'Greek Theater'],
    ('Boston, MA', 'Boston Music Hall'): ['Music Hall'],
    ('Boulder, CO', 'Folsom Field, University of Colorado'): ['Folsom Field, U of Colorado', 'Folsom Field', 'Folsom Field, U. of Colorado'],
    ('Buffalo, NY', 'Buffalo Memorial Auditorium'): ['War Memorial', 'Community War Memorial Auditorium'],
    ('Burlington, VT', 'Patrick Gymnasium, University of Vermont'): ['Patrick Gymnasium - University of Vermont', 'Patrick Gymnasium, U of Vermont'],
    ('Champaign, IL', 'Assembly Hall, University of Illinois'): ['Assembly Hall, University Of Illinois', 'Assembly Hall', 'Assembly Hall, U. of Il.'],
    ('Chicago, IL', 'International Amphitheatre'): ['International Amphitheater'],
    ('Chicago, IL', 'Uptown Theatre'): ['Uptown Theater', 'Upltown Theater'],
    ('Chicago, IL', 'UIC Pavilion, University of Illinois'): ['UIC Pavilion', 'UIC Pavilion - University of Illinois'],
    ('Clarkston, MI', 'Pine Knob Music Theatre'): ['Pine Knob Music Theater'],
    ('Cleveland, OH', 'Cleveland Public Hall'): ['Public Hall'],
    ('Denver, CO', 'McNichols Sports Arena'): ['McNichols Arena'],
    ('Eugene, OR', 'McArthur Court, University of Oregon'): ['McArthur Court, U of Oregon'],
    ('Hampton, VA', 'Hampton Coliseum'): ['Coliseum'],
    ('Hartford, CT', 'Hartford Civic Center'): ['Civic Center', 'Civiv Center', 'Covoc Center'],
    ('Inglewood, CA', 'Great Western LA Forum'): ['The Forum', 'Great Western Forum'],
    ('Irvine, CA', 'Irvine Meadows Amphitheatre'): ['Irvine Meadows'],
    ('Ithaca, NY', 'Barton Hall, Cornell University'): ['Barton Hall, Cornell U'],
    ('Kansas City, KS', 'Soldiers and Sailors Memorial Hall'): ['Soldiers & Sailors Memorial Auditorium', "Soldiers' and Sailors' Memorial Hall", "Soldier's And Sailors Memorial Hall"],
    ('Kansas City, MO', 'Kansas City Municipal Auditorium'): ['Kansas City Municipal Auditorium Arena'],
    ('Kansas City, MO', 'Starlight Theatre'): ['Starlight Theater'],
    ('Landover, MD', 'Capital Centre'): ['Capitol Centre'],
    ('London, England', 'The Strand Lyceum'): ['Strand Lyceum'],
    ('Los Angeles, CA', 'Los Angeles Sports Arena'): ['Sports Arena'],
    ('Los Angeles, CA', 'Pauley Pavilion, UCLA'): ['Pauley Pavilion - University of California'],
    ('Maple, Ontario, Canada', 'Kingswood Music Theatre'): ['Kingswood Music Theater'],
    ('Maryland Heights, MO', 'Riverport Amphitheatre'): ['Riverport Amphitheater'],
    ('Mill Valley, CA', "Ace's Studio"): ["Ace's", "Ace's studio"],
    ('Milwaukee, WI', 'Milwaukee Performing Arts Center'): ['Performing Arts Center'],
    ('Milwaukee, WI', 'The Mecca'): ['Mecca'],
    ('Morrison, CO', 'Red Rocks Amphitheatre'): ['Red Rocks Ampitheatre', 'Red Rocks Amphitheater'],
    ('New Haven, CT', 'Veterans Memorial Coliseum'): ["Veterans' Memorial Coliseum"],
    ('New York, NY', 'Fillmore East'): ['Fillmore East (Early show)', 'Fillmore East (Early and Late Shows)', 'Fillmore East (Late Show)'],
    ('Oakland, CA', 'Oakland-Alameda County Coliseum Arena'): ['Oakland Coliseum Arena', 'Oakland Coliseum', 'Coliseum Arena', 'Coliseum Arean'],
    ('Oakland, CA', 'Oakland-Alameda County Coliseum Stadium'): ['Coliseum Stadium'],
    ('Oakland, CA', 'Oakland Auditorium Arena'): ['Oakland Auditorium'],
    ('Oakland, CA', 'Henry J. Kaiser Convention Center'): ['Henry J Kaiser Convention Center', 'Henry J. Kaiser Auditorium'],
    ('Palo Alto, CA', 'Frost Amphitheatre, Stanford University'): ['Frost Amphitheatre', 'Frost Amphitheatre - Stanford University'],
    ('Passaic, NJ', 'Capitol Theatre'): ['Capitol Theater'],
    ('Pembroke Pines, FL', 'The Sportatorium'): ['Sportatorium'],
    ('Philadelphia, PA', 'John F. Kennedy Stadium'): ['John F Kennedy Stadium'],
    ('Phoenix, AZ', 'Blockbuster Desert Sky Pavilion'): ['Blockbuster Desert Sky Pavillion', 'Desert Sky Pavilion'],
    ('Pittsburgh, PA', 'Stanley Theatre'): ['Stanley Theater'],
    ('Pittsburgh, PA', 'Pittsburgh Civic Arena'): ['Civic Arena'],
    ('Port Chester, NY', 'Capitol Theatre'): ['Capitol Theater'],
    ('Portland, OR', 'The Crystal Ballroom'): ['Crystal Ballroom'],
    ('Portland, OR', "Springer's Inn"): ["Springer's Inn Portland"],
    ('Portland, OR', 'Paramount Theatre'): ['Paramount Theater'],
    ('Portland, OR', 'Portland Memorial Coliseum'): ['Memorial Coliseum'],
    ('Queens, NY', 'NY State Pavilion, Flushing Meadows Park'): ['NY State Pavilion, Flushing Meadow Park'],
    ('Richfield, OH', 'Richfield Coliseum'): ['Coliseum'],
    ('Rochester, NY', 'Rochester Community War Memorial Auditorium'): ['Rochester Community War Memorial', 'Community War Memorial Auditorium', 'War Memorial Auditorium'],
    ('Rochester, NY', 'Silver Stadium'): ['Rochester Silver Stadium'],
    ('Rosemont, IL', 'Rosemont Horizon'): ['Rosemont Horizon Arena'],
    ('Sacramento, CA', 'Cal Expo Amphitheatre'): ['Cal Expo'],
    ('San Diego, CA', 'Golden Hall, San Diego Community Concourse'): ['Golden Hall', 'Golden Hall Community Concourse', 'Golden Hall, Community Concourse', 'Golden Hall, Community Concorse', 'Golden Hall - San Diego Community Concourse'],
    ('San Diego, CA', 'San Diego Sports Arena'): ['San Diego International Sports Arena'],
    ('San Francisco, CA', 'Orpheum Theatre'): ['Orpheum Theater'],
    ('San Francisco, CA', 'Warfield Theatre'): ['Warfield Theater'],
    ('San Francisco, CA', 'San Francisco Civic Auditorium'): ['Civic Auditorium', 'San Francisco Civic Center'],
    ('San Rafael, CA', 'Club Front Studio'): ['Club Front', 'Le Club Front Studios', 'Club Front - Grateful Dead Studio'],
    ('San Rafael, CA', 'Marin Veterans Memorial Auditorium'): ['Marin County Veterans Auditorium'],
    ('Springfield, MA', 'Springfield Civic Center Arena'): ['Springfield Civic Center'],
    ('St. Louis, MO', 'The Fabulous Fox Theatre'): ['Fox Theatre'],
    ('St. Petersburg, FL', 'Bayfront Center Arena'): ['Bayfront Center'],
    ('Stony Brook, NY', 'Gym, SUNY Stony Brook'): ['Gym, SUNY (Early and Late Shows)', 'Gym, S.U.N.Y.'],
    ('Syracuse, NY', 'Onondaga County War Memorial'): ['Onondaga War Memorial', 'Onongada County War Memorial'],
    ('Uniondale, NY', 'Nassau Veterans Memorial Coliseum'): ['Nassau Coliseum'],
    ('Upper Darby, PA', 'Tower Theatre'): ['Tower Theater', 'The Tower Theatre'],
}
ROOM = {(c, old): new for (c, new), olds in SAME_ROOM.items() for old in olds}
# The plain "Oakland-Alameda County Coliseum" was the arena except on these five nights; December 16 and 17, 1986 and December 31, 1991 were marked as the stadium and were in the arena.
OAKLAND = {'1974-06-08', '1989-05-27', '1987-07-24', '1976-10-09', '1976-10-10'}
# The room's own city, where the tape names the one next door, and single typos.
ROOM_CITY = {'Campus Stadium, UC Santa Barbara': 'Santa Barbara, CA', 'Irvine Meadows': 'Irvine, CA', 'Irvine Meadows Amphitheatre': 'Irvine, CA', 'Rosemont Horizon': 'Rosemont, IL', 'Rich Stadium': 'Orchard Park, NY', 'Metropolitan Sports Center': 'Bloomington, MN', 'Hollywood Bowl': 'Hollywood, CA',
             'American Studios': 'North Hollywood, CA', 'Soldiers and Sailors Memorial Hall': 'Kansas City, KS', "Soldiers' and Sailors' Memorial Hall": 'Kansas City, KS', "Soldier's And Sailors Memorial Hall": 'Kansas City, KS', 'Assembly Hall, U. of Il.': 'Champaign, IL'}
TYPO = {'Civiv': 'Civic', 'Covoc': 'Civic', 'Upltown': 'Uptown', 'Onongada': 'Onondaga', 'Pavillion': 'Pavilion', 'Ampitheatre': 'Amphitheatre', 'Ampitheater': 'Amphitheater', 'Concorse': 'Concourse', 'Arean': 'Arena', 'Rehersal': 'Rehearsal', 'Warfiled': 'Warfield'}
# Soundboard and audience tape on one recording, each for part of the night.
MIXED = ['1969-07-12', '1970-02-05', '1970-02-08', '1970-09-18', '1972-04-24', '1972-05-07', '1972-07-16', '1972-10-27', '1973-03-30', '1973-09-15', '1973-09-20', '1978-01-15', '1978-05-06', '1979-10-25', '1980-09-06', '1980-10-02', '1984-04-27']

# A fifth or more of the setlist is missing and Archive.org has no fuller tape (looked at by hand, January 2027; nights whose listed setlist is the doubtful part are left out).
PARTIAL = dict.fromkeys('''
1966-07-17 1967-11-11 1968-01-20 1968-01-27 1968-03-03 1968-06-14 1968-12-20 1969-02-07 1969-04-11 1969-05-03 1969-09-06 1969-09-07 1969-09-26
1969-09-27 1969-10-24 1969-10-25 1969-10-26 1969-11-08 1969-12-20 1969-12-21 1970-02-02 1970-02-04 1970-03-07 1970-03-21 1970-05-03 1970-05-16
1970-06-06 1970-06-24 1970-07-16 1970-08-17 1970-10-10 1971-03-21 1971-04-15 1972-04-21 1972-10-21 1972-11-18 1972-12-10 1973-02-19 1973-02-22
1973-02-24 1973-06-29 1973-10-23 1973-11-01 1973-12-10 1977-10-07 1979-02-07'''.split(), 'part')

# Tapes that are not a concert: studio, rehearsal, demo, soundcheck, compilation. They stay on the list (people look for them), the page says what they are, and no "longest version" comes from one.
NOT_A_CONCERT = re.compile(r"studio|session|rehear?s|practice|club front|\bdemo\b|mixes|fan (mix|compilation)|recordings?\b|record plant|sound city|^ace's|pacific high|mickey's", re.I)
NOT_CONCERTS = {'1966-02-05', '1966-10-31', '1978-09-13', '1978-11-25', '1990-09-28', '1973-11-28', '1995-03-28'}     # short takes of two songs at a house, a film soundtrack, soundcheck, a cancellation announcement, rehearsal, Seastones tapes, an ear-monitor test
PLAYED_LIVE = {'1966-02-25', '1966-03-19', '1967-04-08', '1969-01-18', '1970-08-30', '1980-04-05', '1981-05-07'}     # in a TV or film studio, but a performance
def words(t):      # the same folding the two searches use (fold() in index.html and functions/mcp.js)
    t = re.sub(r"['’.]", '', t.lower().replace('&', ' and ')); t = re.sub(r'amph?ith?eat(er|re)', 'amphitheater', t).replace('theatre', 'theater').replace('centre', 'center')
    return {'university' if w in ('u', 'univ') else w for w in re.findall(r'[^\W_]+', t)}
def concert(d, s): return d in PLAYED_LIVE or d not in NOT_CONCERTS and not NOT_A_CONCERT.search(s.get('venue') or '')

def tidy(c):
    c = re.sub(r'\s+', ' ', re.sub(r'\s+,', ',', c or '')).strip(); c = CITY.get(c, c); a, _, b = c.rpartition(', '); return f'{a}, {END[b]}' if a and b in END else c

def apply(shows):
    for d, real in MOVED.items():
        if real in shows: shows.pop(d, None)
    for d, (i, k) in TAPE.items():
        shows.setdefault(d, {'id': i, 'venue': '', 'city': ''}).update(id=i, type=k); shows[d].pop('partial', None)
    for d, (v, c, *label) in PLACE.items():
        if d in shows:
            shows[d].update(venue=v, city=c); shows[d].pop('aka', None)
            if label: shows[d]['aka'] = label[0]
    for d, s in shows.items():
        v = re.sub(r'\s+', ' ', s.get('venue') or '').strip()
        for a, b in TYPO.items(): v = v.replace(a, b)
        c = ROOM_CITY.get(v, tidy(s.get('city'))); v = ROOM.get((c, v), v)
        if c == 'Oakland, CA' and v.startswith('Oakland-Alameda County Coliseum'): v = 'Oakland-Alameda County Coliseum ' + ('Stadium' if d in OAKLAND else 'Arena')
        old = ' '.join(x for x in (s.get('venue'), s.get('city')) if x)      # a name people may still search for, kept only when its words are gone
        if words(old) - words(v + ' ' + c) and d not in PLACE and 'Oakland-' not in v: s['aka'] = old
        s['venue'], s['city'] = v, c
        if d in MIXED: s['type'] = 'mix'
        for k, on in (('partial', PARTIAL.get(d)), ('other', not concert(d, s))):
            if on: s[k] = on if k == 'partial' else 1
            elif k == 'other' or d in PARTIAL: s.pop(k, None)
    return dict(sorted(shows.items()))

if __name__ == '__main__':
    s = json.load(open('shows.json', encoding='utf-8')); n = len(s); s = apply(s)
    with open('shows.json', 'w', encoding='utf-8') as f: json.dump(s, f, indent=2, ensure_ascii=False)
    print(n, '->', len(s), 'shows')
