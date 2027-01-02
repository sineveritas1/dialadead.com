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
    '1966-11-29': ('gd66-11-29.sbd.ret.20448.sbeok.shnf', 'sbd'),  # 64% of the setlist, now 86%
    '1967-08-05': ('gd1967-08-05.169430.sbd.flegel.flac1648', 'sbd'),  # 15% of the setlist, now 62%
    '1967-10-22': ('gd1967-10-22.116228.sbd.kaplan.flac16', 'sbd'),  # 62% of the setlist, now 88%
    '1967-11-11': ('gd1967-11-11.141133.sbd.dalton.miller.sirmick.flac1644', 'sbd'),  # 56% of the setlist, now 78%
    '1969-02-07': ('gd1969-02-07.137392.sbd.wise.sirmick.sbeok.flac16', 'sbd'),  # 64% of the setlist, now 100%
    '1969-04-15': ('gd69-04-15.aud.miller.31435.sbeok.flacf', 'aud'),  # 33% of the setlist, now 93%
    '1969-06-22': ('gd69-06-22.aud.hanno.8836.sbefail.shnf', 'aud'),  # 18% of the setlist, now 100%
    '1969-07-12': ('gd69-07-12.sbd-aud.hanno.4645.sbeok.shnf', 'aud'),  # 42% of the setlist, now 100%
    '1969-11-02': ('gd1969-11-02.sbd.miller.32350.sbeok.flac16', 'sbd'),  # 46% of the setlist, now 100%
    '1969-11-07': ('gd1969-11-07.sbd.miller.119628.flac16', 'sbd'),  # now with song names
    '1970-02-05': ('gd1970-02-05.168280.aud.sbd.flegel.flac1644', 'aud'),  # 59% of the setlist, now 100%
    '1970-03-21': ('gd1970-03-21.late.aud.lee.pcrp.21779.shnf', 'aud'),  # 38% of the setlist, now 62%
    '1970-05-01': ('gd1970-05-01.sbd.miller.95683.sbeok.flac16', 'sbd'),  # 61% of the setlist, now 100%
    '1970-06-04': ('gd1970-06-04.123799.mtx.olsen.droncit.dusborne.flac16', 'sbd'),  # 12% of the setlist, now 96%
    '1970-09-18': ('gd70-09-18.sbd-aud.cotsman.17893.sbeok.shnf', 'aud'),  # 41% of the setlist, now 100%
    '1970-10-31': ('gd1970-10-31.122042.sbd.deluca.Digitalrbb.miller.flac1648', 'sbd'),  # 54% of the setlist, now 92%
    '1970-11-13': ('gd1970-11-13.179403.sbd.cassidy.minches.miller.t.flac1648', 'sbd'),  # new to the list
    '1970-11-14': ('gd1970-11-14.179273.sbd.cassidy.minches.miller.t.flac1648', 'sbd'),  # new to the list
    '1970-12-23': ('gd1970-12-23.132343.sbd.miller.flac16', 'sbd'),  # 50% of the setlist, now 100%
    '1971-01-21': ('gd1971-01-21.131516.aud.miller.flac24', 'aud'),  # 28% of the setlist, now 72%
    '1971-05-29': ('gd71-05-29.aud.cotsman.19153.sbeok.shnf', 'aud'),  # 41% of the setlist, now 100%
    '1971-05-30': ('gd71-05-30.aud.miller.31968.sbeok.flacf', 'aud'),  # 48% of the setlist, now 95%
    '1971-12-01': ('gd71-12-01.aud.minches-vernon.24765.sbeok.shnf', 'aud'),  # 40% of the setlist, now 100%
    '1972-05-07': ('gd72-05-07.sbd-aud.clugston.9193.sbeok.shnf', 'aud'),  # 46% of the setlist, now 96%
    '1972-05-24': ('gd1972-05-24.aud.jones.macdonald.sirmick.24068.sbeok.shnf', 'aud'),  # 28% of the setlist, now 80%
    '1972-09-16': ('gd72-09-16.sbd.cotsman.9247.sbeok.shnf', 'sbd'),  # 29% of the setlist, now 100%
    '1972-10-24': ('gd1972-10-24.sonyecm250.unknown.miller.97614.sbeok.flac16', 'aud'),  # 22% of the setlist, now 100%
    '1972-10-27': ('gd72-10-27.sbd-aud.cousinit.19630.sbeok.shnf', 'aud'),  # 46% of the setlist, now 89%
    '1972-11-13': ('gd72-11-13.aud.hanno.10089.sbeok.shnf', 'aud'),  # 9% of the setlist, now 100%
    '1973-09-15': ('gd73-09-15.aud-sbd.cotsman.16174.sbeok.shnf', 'aud'),  # 48% of the setlist, now 100%
    '1973-09-20': ('gd73-09-20.aud-sbd.cotsman.11618.sbeok.shnf', 'aud'),  # 42% of the setlist, now 95%
    '1974-09-09': ('gd1974-09-09.135655.sbd.new.patched.miller.flac16', 'sbd'),  # 63% of the setlist, now 95%
    '1976-07-16': ('gd76-07-16.menke.cribbs.16943.sbeok.shnf', 'aud'),  # 43% of the setlist, now 95%
    '1976-09-30': ('gd1976-09-30.137537.mtx.dusborne.flac16', 'sbd'),  # 37% of the setlist, now 89%
    '1976-10-03': ('gd76-10-03.aud.weiner.19415.sbeok.shnf', 'aud'),  # 30% of the setlist, now 85%
    '1977-02-27': ('gd77-02-27.bertrando.vernon.10378.sbeok.shnf', 'aud'),  # 24% of the setlist, now 94%
    '1977-05-01': ('gd77-05-01.aud.goodbear.11941.sbeok.shnf', 'aud'),  # 28% of the setlist, now 100%
    '1977-05-03': ('gd1977-05-03.aud.glassberg.motb.0042.86241.flac16', 'aud'),  # 50% of the setlist, now 91%
    '1977-10-06': ('gd77-10-06.sbd.gorinsky.5804.sbeok.shnf', 'sbd'),  # 28% of the setlist, now 100%
    '1978-01-15': ('gd78-01-15.sbd-aud.citsman.13252.sbeok.shnf', 'aud'),  # 56% of the setlist, now 100%
    '1978-02-04': ('gd78-02-04.aud.vernon.12199.sbeok.shnf', 'aud'),  # 44% of the setlist, now 100%
    '1978-04-06': ('gd1978-04-06.sbd.miller.81307.sbeok.flac16', 'sbd'),  # now with song names
    '1978-05-06': ('gd78-05-06.sbd-aud.cotsman.13726.sbeok.shnf', 'aud'),  # 29% of the setlist, now 100%
    '1978-05-13': ('gd78-05-13.rolfe.weiner.17406.sbeok.shnf', 'aud'),  # 47% of the setlist, now 100%
    '1978-05-16': ('gd78-05-16.akg.weiner.8333.sbeok.shnf', 'aud'),  # 26% of the setlist, now 100%
    '1978-08-30': ('gd78-08-30.aud.wiley.11479.sbeok.shnf', 'aud'),  # 56% of the setlist, now 100%
    '1978-11-16': ('gd78-11-16.nak300.wiley.11487.sbeok.shnf', 'aud'),  # 50% of the setlist, now 100%
    '1978-12-19': ('gd78-12-19.aud-sony.wagner.19507.sbeok.flacf', 'aud'),  # 52% of the setlist, now 95%
    '1979-02-03': ('gd1979-02-03.154522.aud.clugston.flac16', 'aud'),  # 57% of the setlist, now 95%
    '1979-02-04': ('gd1979-02-04.154716.aud.clugston.flac1648', 'aud'),  # 45% of the setlist, now 100%
    '1979-02-10': ('gd1979-02-10.sonyecm250.walker-scotton.miller.fix.97354.sbeok.flac16', 'aud'),  # 53% of the setlist, now 100%
    '1979-06-28': ('gd1979-06-28.179020.sbd.miller.flac1648', 'sbd'),  # 43% of the setlist, now 100%
    '1979-08-14': ('gd79-08-14.aud.munder.9563.sbeok.shnf', 'aud'),  # 37% of the setlist, now 100%
    '1979-10-24': ('gd1979-10-24.151424.sbd.gems.flac16', 'sbd'),  # 41% of the setlist, now 100%
    '1979-10-25': ('gd79-10-25.set1aud-set2sbd.miller.22792.sbeok.shnf', 'aud'),  # 47% of the setlist, now 100%
    '1979-12-27': ('gd1979-12-27.senn421.walker-scotton.miller.89199.flac16', 'aud'),  # 42% of the setlist, now 89%
    '1980-05-10': ('gd1980-05-10.110830.fob.nak700.glassberg.motb0161.flac16', 'aud'),  # 38% of the setlist, now 100%
    '1980-05-29': ('gd80-05-29.aud.vernon.14836.sbeok.shnf', 'aud'),  # 45% of the setlist, now 95%
    '1980-05-31': ('gd80-05-31.aud.munder.11927.sbeok.shnf', 'aud'),  # 52% of the setlist, now 100%
    '1980-06-05': ('gd80-06-05.senn421.jeffm.4663.sbeok.shnf', 'aud'),  # 43% of the setlist, now 91%
    '1980-06-29': ('gd1980-06-29.128523.naks.mason.flac16', 'aud'),  # 40% of the setlist, now 95%
    '1980-08-20': ('gd80-08-20.naks.munder.8740.sbeok.shnf', 'aud'),  # 53% of the setlist, now 100%
    '1980-08-31': ('gd80-08-31.senn421-wise.popi.7456.sbeok.shnf', 'aud'),  # 48% of the setlist, now 100%
    '1980-09-06': ('gd80-09-06.sbd_aud.miller.25560.sbeok.shnf', 'aud'),  # 54% of the setlist, now 100%
    '1980-09-25': ('gd80-09-25.menke.vernon.7303.sbeok.shnf', 'aud'),  # 25% of the setlist, now 96%
    '1980-09-27': ('gd80-09-27.sbd.clugston.11590.sbeok.shnf', 'sbd'),  # 30% of the setlist, now 97%
    '1980-10-02': ('gd1980-10-02.sbd.aud.miller.114364.flac16', 'aud'),  # 29% of the setlist, now 100%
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
    '1986-06-30': ('gd86-06-30.aud.eD.12935.sbeok.shnf', 'aud'),  # 53% of the setlist, now 100%
    '1987-09-11': ('gd87-09-11.schoeps.dipietro.8906.sbeok.shnf', 'aud'),  # 56% of the setlist, now 100%
    '1988-06-25': ('gd88-06-25.schoeps-fob.unknown.8478.sbeok.shnf', 'aud'),  # was a fan compilation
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
    '1994-06-13': ('gd94-06-13.schoeps.pujol.8239.sbeok.shnf', 'aud'),  # 27% of the setlist, now 93%
    '1994-07-26': ('gd1994-07-26.AKG451.Darbys2nd.120292.Flac2448', 'aud'),  # 5% of the setlist, now 81%
    '1994-08-01': ('gd94-08-01.neumann.nawrocki.12522.sbeok.shnf', 'aud'),  # 56% of the setlist, now 94%
    '1994-09-16': ('gd94-09-16.akg.seff.2642.sbeok.shnf', 'aud'),  # 43% of the setlist, now 76%
    '1995-02-25': ('gd1995-02-25.aud.seff.4777.shnf', 'aud'),  # 20% of the setlist, now 100%
    '1995-05-24': ('gd1995-05-24.nuemannKM140.unknown.larson.35153.sbeok.flac16', 'aud'),  # 17% of the setlist, now 83%
    '1995-06-21': ('gd95-06-21.naks.5971.sbeok.shnf', 'aud'),  # 7% of the setlist, now 93%
}

# Tapes that are not a concert: studio, rehearsal, demo, soundcheck, compilation. They stay on the list (people look for them), the page says what they are, and no "longest version" comes from one.
NOT_A_CONCERT = re.compile(r"studio|session|rehear?s|practice|club front|\bdemo\b|mixes|fan (mix|compilation)|recordings?\b|record plant|sound city|^ace's|pacific high|mickey's", re.I)
NOT_CONCERTS = {'1978-09-13', '1978-11-25', '1990-09-28', '1973-11-28', '1995-03-28'}     # soundcheck, a cancellation announcement, rehearsal, Seastones tapes, an ear-monitor test
PLAYED_LIVE = {'1966-03-19', '1967-04-08', '1969-01-18', '1970-08-30', '1980-04-05', '1981-05-07'}     # in a TV or film studio, but a performance
def concert(d, s): return d in PLAYED_LIVE or d not in NOT_CONCERTS and not NOT_A_CONCERT.search(s.get('venue') or '')

def tidy(c):
    c = re.sub(r'\s+', ' ', re.sub(r'\s+,', ',', c or '')).strip(); c = CITY.get(c, c); a, _, b = c.rpartition(', '); return f'{a}, {END[b]}' if a and b in END else c

def apply(shows):
    for d, real in MOVED.items():
        if real in shows: shows.pop(d, None)
    for d, (i, k) in TAPE.items():
        shows.setdefault(d, {'id': i, 'venue': '', 'city': ''}).update(id=i, type=k); shows[d].pop('partial', None)
    for d, (v, c) in PLACE.items():
        if d in shows: shows[d].update(venue=v, city=c)
    for s in shows.values(): s['city'] = tidy(s.get('city')); s['venue'] = re.sub(r'\s+', ' ', s.get('venue') or '').strip()
    return dict(sorted(shows.items()))

if __name__ == '__main__':
    s = json.load(open('shows.json', encoding='utf-8')); n = len(s); s = apply(s)
    with open('shows.json', 'w', encoding='utf-8') as f: json.dump(s, f, indent=2, ensure_ascii=False)
    print(n, '->', len(s), 'shows')
