import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,args:["--enable-unsafe-swiftshader"]});
try {
 const page=await browser.newPage({viewport:{width:1440,height:940}});
 const errors=[];
 page.on("pageerror",e=>errors.push(String(e)));
 page.on("console",m=>{if(m.type()==="error")errors.push(m.text())});
 await page.goto(process.env.PLANNER_URL||"http://127.0.0.1:8725");
 const button=name=>page.locator("section").getByRole("button",{name,exact:true}).click();
 await button("Explore 3D");
 await page.getByText(/Posed people/).waitFor({timeout:45000});
 for(const view of ["Street","Garden","Inside"]){
   await button(view);
   await page.waitForTimeout(850);
   await page.screenshot({path:"output/p6/Planner-"+view+".png"});
   const control=page.locator(".switches").getByLabel(view==="Street"?"Traffic":"People",{exact:true});
   const box=page.locator(".studio canvas");
   const before=await box.screenshot();
   await control.uncheck();
   await page.waitForTimeout(650);
   assert.ok(!before.equals(await box.screenshot()),view+" did not change");
   await control.check();
 }
 await page.getByLabel("Design option",{exact:true}).selectOption("blank");
 await page.getByText(/Cast hidden/).waitFor();
 assert.equal(await page.locator(".presets").getByText("Street").count(),0);
 assert.deepEqual(errors,[]);
 console.log("P6 GLB loaded, both toggles affect the canvas and blank layout suppresses the cast");
}finally{await browser.close()}
