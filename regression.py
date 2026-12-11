"""Kør: python LaeseTracker-regression.py index.html
Kræver playwright og Chromium. Isoleret browser, ingen rigtige elevdata eller GitHub-kald.
"""
import sys, pathlib
from playwright.sync_api import sync_playwright
path=pathlib.Path(sys.argv[1]).resolve()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium' if pathlib.Path('/usr/bin/chromium').exists() else None,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1600,'height':900})
    page.route('https://**/*',lambda r:r.abort())
    errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
    page.route('http://tracker.test/**',lambda r:r.fulfill(status=200,content_type='text/html',body=path.read_text()) if r.request.url=='http://tracker.test/' else r.abort()); page.goto('http://tracker.test/'); page.wait_for_timeout(200)
    tests=[('Tom opstart', '!!document.getElementById("overview")'),]
    page.evaluate('''()=>{state=newState();state.cohorts=[{id:'c',name:'7.B'},{id:'d',name:'8.A'}];state.years=[{id:'y',cohortId:'c',label:'2026/27',name:'7.B',grade:'7'},{id:'z',cohortId:'d',label:'2026/27',name:'8.A',grade:'8'}];state.students=[{id:'a',name:'Test A'},{id:'b',name:'Test B'},{id:'x',name:'Test X'}];state.memberships=[{studentId:'a',yearId:'y'},{studentId:'b',yearId:'y'},{studentId:'x',yearId:'z'}];const base={title:'Testbog',author:'Testforfatter',start:'2026-09-29',end:'2026-10-02',pages:100,startPage:1,status:'done',readingMode:'read',cohortId:'c'};state.books=[{...base,id:'1',studentId:'a',rating:0},{...base,id:'2',studentId:'b',rating:4},{...base,id:'3',studentId:'x',cohortId:'d',title:'Anden bog',rating:5},{...base,id:'4',studentId:'a',title:'Uden rating',rating:null}];selectedCohort='c';selectedYear='all';selectedStudent='a';save();render();}''')
    tests += [('Klasseisolering','booksInScope().length===3'),('Nulrating tæller','groupedBooks(displayBooks()).find(b=>b.title==="Testbog").average===2'),('Ingen rating er null','groupedBooks(displayBooks()).find(b=>b.title==="Uden rating").average===null'),('Månedsfordeling','monthlySeries([state.books[0]],"read").map(x=>x.value).join(",")==="50,50"'),('Offentlig bogreol isoleret','publicShelfPayload().books.length===2'),('Offentlig HTML uden database','!publicShelfHtml().includes("laesetracker_v2")'),('Unikke bogreolsfiler','shelfFileName(cohort("c"))!==shelfFileName(cohort("d"))'),('Metadata bevares ved tomme felter','(()=>{let b=state.books[0];saveBookMetadata(b,"https://example.org/book",true,"https://example.org/cover",100,0,true);saveBookMetadata(state.books[1],"",false,"",100,0,false);return bookInfoFor(b.title).isSeries&&bookInfoFor(b.title).descriptionUrl==="https://example.org/book"&&coverFor(b.title)==="https://example.org/cover"})()'),('Klassebibliotek samler titler','(()=>{switchTab("library");return document.querySelectorAll("[data-library-edit]").length===2})()'),('Manglende rating','document.querySelectorAll("[data-missing-rating]").length===1'),('Ratingdialog åbner og lukker','(()=>{const d=document.getElementById("missingratingsdialog");if(d.open)return false;document.getElementById("openmissingratings").click();if(!d.open)return false;document.getElementById("closemissingratings").click();return !d.open&&tab==="library"})()'),('Elevredigering bliver på elev','(()=>{switchTab("students");document.querySelector("#students [data-edit]").click();return tab==="students"&&document.getElementById("books").classList.contains("student-edit-modal")})()'),('Gemte data kan læses','validate(JSON.parse(localStorage.getItem(KEY)))')]
    tests += [('Upload prioriteres og bevares', '(()=>{const title="Testbog",image="data:image/jpeg;base64,AAAA";storeCover(title,image);return chosenCover({},title,"https://example.org/new")===image&&chosenCover({_coverDraft:""},title,"")===""&&publicShelfPayload().books.find(b=>b.title===title).cover===image})()'),('Upload i bibliotek', '(()=>{openLibraryEdit("Testbog");const ok=!!document.querySelector("#libraryform input[type=file]");document.getElementById("librarydialog").close();return ok})()'),('Upload i registrering', '!!document.querySelector("#bookform input[type=file]")')]
    tests += [('Defekte forsider på tværs af klasser', '(()=>{storeCover("Anden bog","https://example.org/broken");coverResults.set("https://example.org/broken","failed");renderOverview();paintCoverWarning();return brokenCovers().length===1&&!$("coverwarning").hidden})()'),('Forsidedialog og redigering', '(()=>{$("opencovercheck").click();const d=$("covercheckdialog");if(!d.open)return false;d.querySelector("[data-fix-cover]").click();const ok=$("librarydialog").open&&!!$("libraryform").querySelector("[type=file]");$("librarydialog").close();return ok})()'),('Upload fjerner advarsel', '(()=>{storeCover("Anden bog","data:image/jpeg;base64,AAAA");paintCoverWarning();return brokenCovers().length===0&&$("coverwarning").hidden})()')]
    failed=0
    for name,expr in tests:
        try: ok=bool(page.evaluate(expr))
        except Exception as e: ok=False; print(str(e))
        print(('OK ' if ok else 'FEJL ')+name);failed+=not ok
    page.reload();page.wait_for_timeout(200)
    ok=page.evaluate('state.books.length===4');print(('OK ' if ok else 'FEJL ')+'Genindlæsning');failed+=not ok
    print('Browserfejl:',errors);failed+=len(errors)
    browser.close()
    print(f'{len(tests)+1} tests; {failed} fejl inkl. browserfejl')
    sys.exit(bool(failed))
