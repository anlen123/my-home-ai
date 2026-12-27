import asyncio
from unittest.mock import patch,AsyncMock
from web_lookup import WebLookup, allowed, public_address, parse, article

async def test():
    for url in ('http://example.com','file:///etc/passwd','https://127.0.0.1/','https://[::1]/','https://127.1/','https://user@example.com','https://host.lan','https://test.com:1987'):
        try:allowed(url)
        except ValueError:continue
        raise AssertionError(url)
    assert all(not public_address(ip) for ip in ['127.0.0.1','192.168.0.1','169.254.169.254','::1','fc00::1','::ffff:10.0.0.1'])
    assert article('<title>Page</title><main><script>hidden</script>safe</main>')==('Page','safe')
    assert list(parse('bing','<rss><item><title>123</title><link>https://example.com</link><description>456</description></item></rss>'))==[('123','https://example.com','456')]
    with patch('web_lookup.search',new_callable=AsyncMock) as search:
        search.return_value=[{'title':'test','url':'https://example.com','summary':'demo'}]
        for text in ['不要联网查今天新闻','查我的配对码','查询我家温度','搜索 127.0.0.1']:
            assert 'error' in await WebLookup(text).web_search()
        search.assert_not_called()
        w=WebLookup('用户本轮：联网查一下大熊猫');assert w.explicit
        await w.web_search('unrelated_private_data');assert 'private' not in search.call_args.args[0]
        with patch('web_lookup.download',new_callable=AsyncMock) as load:
            load.return_value=('https://example.com','<p>sample</p>')
            assert (await w.web_read(1))['body']=='sample';assert 'error' in await w.web_read(99)
    print('public web lookup regression tests OK')

if __name__=='__main__':asyncio.run(test())
