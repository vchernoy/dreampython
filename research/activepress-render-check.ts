import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { compileSitePageMdx } from "../course-platform/lib/mdx-site-compile";
import { buildSiteMounts } from "../course-platform/lib/build-site-mounts";
const requirePlatform=createRequire(path.resolve("../course-platform/package.json"));
const {renderToStaticMarkup}=requirePlatform("react-dom/server");
const {fromHtml}=requirePlatform("hast-util-from-html");
function pythonFences(source:string):string[]{
 return [...source.matchAll(/^```py[ \t]*\n([\s\S]*?)^```[ \t]*$/gm)].map(m=>m[1]!);
}
function walk(node:any, pred:(x:any)=>boolean):any[]{
 return [...(pred(node)?[node]:[]),...(node.children??[]).flatMap((c:any)=>walk(c,pred))];
}
function getText(n:any):string{return n.type==="text"?n.value:(n.children??[]).map(getText).join("");}
async function main(){
 let total=0,checked=0,allPre=0,errors:string[]=[];
 fs.mkdirSync("rendered",{recursive:true});
 for (const site of ["dream-python","dream-python-ru"]) {
  const folder=site.endsWith("-ru")?"docs":"docs_en";
  for(const f of fs.readdirSync("content/sites/"+site+"/pages")){
   const page=f.replace(/\.mdx$/,"");
   const source=fs.readFileSync("content/sites/"+site+"/pages/"+f,"utf8");
   const html=renderToStaticMarkup(await compileSitePageMdx({siteSlug:site,pageSlug:page,source,language:site.endsWith("-ru")?"ru":"en",preview:true,signedOut:true}));
   const tree=fromHtml(html,{fragment:true});
   const pres=walk(tree,x=>x.tagName==="pre");allPre+=pres.length;
   const actual=walk(tree,x=>x.tagName==="code" && x.properties?.className?.includes("language-py")).map(getText);
   const expected=pythonFences(source);
   if(actual.length!==expected.length||actual.some((x,i)=>x!==expected[i]))errors.push(site+"/"+page+" fence count expected "+expected.length+" actual "+actual.length+" first difference "+actual.findIndex((x,i)=>x!==expected[i]));
   if(page!=="index"){
     const original=fs.readFileSync("../dreampython/"+folder+"/"+page.replace(/-/g,"_")+".md","utf8");
     if(JSON.stringify(expected)!==JSON.stringify(pythonFences(original)))errors.push("source modified "+site+"/"+page);
   }
   const text=getText(tree);
   if(page==="mortgage-calculator"&&!text.includes("$20,000 + $6,020.57"))errors.push("currency missing "+site);
   if(page==="leetcode-239"&&!text.includes("k << n"))errors.push("comparison missing "+site);
   if(page==="math"&&!walk(tree,x=>x.properties?.className?.includes("katex")).length)errors.push("math missing "+site);
   if(["leetcode-239","mortgage-calculator","dynamic-programming","strings-and-string-formatting"].includes(page)) fs.writeFileSync("rendered/"+site+"-"+page+".html",html);
   total++;checked+=expected.length;
  }
 }
 const mounts=buildSiteMounts();
 fs.writeFileSync("mounts.json",JSON.stringify(mounts,null,2));
 console.log({total,checked,allPre,errors});
 console.log("mount keys",Object.keys(mounts));
 if(errors.length)process.exitCode=1;
}
main().catch(e=>{console.error(e);process.exitCode=1});
