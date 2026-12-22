[← orunatsu](./README.md)

# 「已保存」。那我刷新了啊？

比如你给自己改了个昵称，点保存。按钮绿了，右上角也换成了新名字。把这时候的截图交给 AI，问它改好了没。

我比较想替它按一下 F5。

写浏览器测试的时候，我会故意给这次改名起个很怪的名字，免得旧数据碰巧就叫这个。点完先看控制台，留一下出错的请求，再刷新，看新名字还在不在。要是页面自己有缓存，那还得再去对一下服务端实际存的值。

顺便说个容易踩的坑。用 Chrome DevTools Protocol 时，光盯着 `Network.loadingFailed` 不一定能看见 404。服务器很顺利地把「没找到」送到了你面前。要找这一类响应，还得看 [responseReceived](https://chromedevtools.github.io/devtools-protocol/tot/Network/#event-responseReceived) 里的状态码。

所以我想要的那张截图，其实是刷新之后的第二张。

<sub>拿改昵称举个例子。文字有 AI 辅助。</sub>
