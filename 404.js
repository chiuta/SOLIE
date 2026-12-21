(function(){
var L=["en", "ro", "fr", "it", "es", "pt", "de", "hu", "sq", "hy", "bg", "hr", "cs", "el", "yi", "mk", "pl", "rom", "ru", "sr", "sk", "tr", "uk", "rue", "crh", "eo", "la", "hi", "bn", "sat", "mr", "gu", "pa", "ta", "te", "kn", "ml", "or", "as", "ur", "ne"],p=location.pathname.split("/").filter(Boolean),q=/quality\.html$/.test(location.pathname),c=null;
for(var i=p.length-1;i>=0;i--){if(L.indexOf(p[i])>=0){c=p[i];break}}
var t="/"+(c&&c!=="en"?c+"/":"")+(q?"quality.html":"");
if(t!==location.pathname)location.replace(t+location.search+location.hash);
})();
